#AWS Lambda エントリーポイントのみ・超スリム化
import json
import logging
import os
import sys
from pathlib import Path
import boto3
from botocore.exceptions import ClientError

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.append(str(CURRENT_DIR))

from calculator import process_attendance
from csv_io import get_fieldnames, to_csv_string
from normalizer import extract_year_month_from_key, get_prev_year_month

logger = logging.getLogger()
logger.setLevel(logging.INFO)

s3_client = boto3.client("s3")
sns_client = boto3.client("sns")

PROCESSED_BUCKET = os.environ.get("PROCESSED_BUCKET", "")
SNS_TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN", "")

# S3イベントをトリガーに勤怠加工・集計・異常通知を実行するメインハンドラー
def lambda_handler(event, context):
    record = event["Records"][0]
    raw_bucket = record["s3"]["bucket"]["name"]
    raw_key = record["s3"]["object"]["key"]

    year, month = extract_year_month_from_key(raw_key)
    target_ym = f"{year}-{month}"
    logger.info(json.dumps({"event": "start_processing", "target_ym": target_ym, "key": raw_key}, ensure_ascii=False))

    raw_obj = s3_client.get_object(Bucket=raw_bucket, Key=raw_key)
    raw_csv_text = raw_obj["Body"].read().decode("utf-8-sig")

    # 前月繰越マスタが存在すれば優先使用し、なければ初期マスタを使用する
    prev_y, prev_m = get_prev_year_month(year, month)
    carryover_key = f"processed/{prev_y}/{prev_m}/employee_master_updated_{prev_y}{prev_m}.csv"
    try:
        master_obj = s3_client.get_object(Bucket=PROCESSED_BUCKET, Key=carryover_key)
        logger.info(json.dumps({"event": "loaded_carryover_master", "key": carryover_key}, ensure_ascii=False))
    except ClientError:
        master_obj = s3_client.get_object(Bucket=raw_bucket, Key="master/employee_master.csv")
        logger.info(json.dumps({"event": "loaded_initial_master", "key": "master/employee_master.csv"}, ensure_ascii=False))

    master_csv_text = master_obj["Body"].read().decode("utf-8-sig")
    daily_rows, summary_rows, errors, next_master_rows = process_attendance(raw_csv_text, master_csv_text, target_ym)
    daily_fields, summary_fields, master_fields = get_fieldnames()

    ym_compact = f"{year}{month}"
    s3_client.put_object(
        Bucket=PROCESSED_BUCKET,
        Key=f"processed/{year}/{month}/attendance_daily_{ym_compact}.csv",
        Body=to_csv_string(daily_rows, daily_fields).encode("utf-8-sig"),
    )
    s3_client.put_object(
        Bucket=PROCESSED_BUCKET,
        Key=f"processed/{year}/{month}/attendance_summary_{ym_compact}.csv",
        Body=to_csv_string(summary_rows, summary_fields).encode("utf-8-sig"),
    )
    s3_client.put_object(
        Bucket=PROCESSED_BUCKET,
        Key=f"processed/{year}/{month}/employee_master_updated_{ym_compact}.csv",
        Body=to_csv_string(next_master_rows, master_fields).encode("utf-8-sig"),
    )

    if errors and SNS_TOPIC_ARN:
        sns_client.publish(
            TopicArn=SNS_TOPIC_ARN,
            Subject=f"[Alert] 勤怠データ異常検知通知 ({target_ym})",
            Message=json.dumps({"target_ym": target_ym, "error_count": len(errors), "errors": errors}, ensure_ascii=False, indent=2),
        )

    logger.info(json.dumps({
        "event": "finish_processing",
        "target_ym": target_ym,
        "daily_count": len(daily_rows),
        "summary_count": len(summary_rows),
        "error_count": len(errors),
    }, ensure_ascii=False))

    return {"statusCode": 200, "target_ym": target_ym, "error_count": len(errors)}
