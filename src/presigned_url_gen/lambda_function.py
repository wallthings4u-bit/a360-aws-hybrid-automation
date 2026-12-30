import json
import logging
import os
import re
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# 署名バージョンv4を明示してS3クライアントを初期化
s3_client = boto3.client("s3", config=Config(signature_version="s3v4"))

RAW_BUCKET = os.environ.get("RAW_BUCKET", "")
PROCESSED_BUCKET = os.environ.get("PROCESSED_BUCKET", "")
URL_EXPIRES_SEC = int(os.environ.get("URL_EXPIRES_SEC", "300"))


# API Gateway用のJSONレスポンスを構築する
def build_response(status_code: int, body: dict) -> dict:
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
        },
        "body": json.dumps(body, ensure_ascii=False),
    }


# リクエストペイロードのアクション種別・年月・ファイル名を検証する
def validate_payload(payload: dict) -> tuple[str, str, str, str]:
    action = str(payload.get("action", "")).strip().lower()
    year = str(payload.get("year", "")).strip()
    month = str(payload.get("month", "")).strip().zfill(2)
    raw_file_name = str(payload.get("file_name", "")).strip()

    if action not in {"upload", "download"}:
        raise ValueError("action は 'upload' または 'download' を指定してください。")

    if not re.fullmatch(r"\d{4}", year) or not re.fullmatch(r"(0[1-9]|1[0-2])", month):
        raise ValueError("year (YYYY) と month (01〜12) を正しく指定してください。")

    # パストラバーサル防止のためベースファイル名のみ抽出
    safe_file_name = os.path.basename(raw_file_name)
    if not safe_file_name or not safe_file_name.endswith(".csv"):
        raise ValueError("file_name は有効な .csv ファイル名を指定してください。")

    return action, year, month, safe_file_name


# API GatewayからのPOSTリクエストを受け、S3署名付きURLを発行するメインハンドラー
def lambda_handler(event, context):
    try:
        raw_body = event.get("body") or "{}"
        payload = json.loads(raw_body) if isinstance(raw_body, str) else raw_body
        action, year, month, file_name = validate_payload(payload)
    except (json.JSONDecodeError, ValueError) as e:
        logger.warning(json.dumps({"event": "validation_error", "error": str(e)}, ensure_ascii=False))
        return build_response(400, {"message": str(e)})

    # アップロード(PUT)とダウンロード(GET)で対象バケット・キーを振り分け
    if action == "upload":
        bucket = RAW_BUCKET
        object_key = f"raw/{year}/{month}/{file_name}"
        client_method = "put_object"
        params = {
            "Bucket": bucket,
            "Key": object_key,
            "ContentType": "text/csv",
        }
    else:
        bucket = PROCESSED_BUCKET
        object_key = f"processed/{year}/{month}/{file_name}"
        client_method = "get_object"
        params = {
            "Bucket": bucket,
            "Key": object_key,
        }

    try:
        presigned_url = s3_client.generate_presigned_url(
            ClientMethod=client_method,
            Params=params,
            ExpiresIn=URL_EXPIRES_SEC,
        )
    except ClientError as e:
        logger.error(json.dumps({"event": "s3_presign_error", "error": str(e)}, ensure_ascii=False))
        return build_response(500, {"message": "署名付きURLの生成に失敗しました。"})

    logger.info(
        json.dumps(
            {
                "event": "presigned_url_generated",
                "action": action,
                "bucket": bucket,
                "key": object_key,
                "expires_in": URL_EXPIRES_SEC,
            },
            ensure_ascii=False,
        )
    )

    return build_response(
        200,
        {
            "action": action,
            "bucket": bucket,
            "key": object_key,
            "expires_in": URL_EXPIRES_SEC,
            "presigned_url": presigned_url,
        },
    )
