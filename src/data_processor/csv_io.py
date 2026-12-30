#CSV変換・カラム定義・ローカル2ヶ月バッチ実行
import csv
import io
import sys
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.append(str(CURRENT_DIR))

from calculator import process_attendance

# 辞書のリストをCSV文字列へ変換する
def to_csv_string(rows: list, fieldnames: list) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()

# 出力用CSVのカラム定義タプル（日次・月次・マスタ）を返す
def get_fieldnames() -> tuple[list, list, list]:
    daily_fields = [
        "year_month", "emp_id", "emp_name", "work_date", "start_time", "end_time",
        "actual_work_hours", "overtime_hours", "night_work_hours",
        "is_overnight", "leave_type", "paid_leave_days",
    ]
    summary_fields = [
        "year_month", "emp_id", "emp_name", "department", "hire_date", "work_days",
        "actual_work_hours", "overtime_hours", "night_work_hours", "holiday_work_hours",
        "overnight_count", "paid_leave_used", "prev_paid_leave", "remaining_paid_leave",
        "other_leave_days","approval_status", "approved_at",
    ]
    master_fields = ["emp_id", "emp_name", "department", "hire_date", "paid_leave_balance"]
    return daily_fields, summary_fields, master_fields

# ローカル環境で2026年12月→2027年1月を連続処理して統合CSVを出力する
def run_local_batch():
    sample_dir = Path(__file__).resolve().parents[2] / "a360_bot_design" / "sample_payloads"
    daily_fields, summary_fields, master_fields = get_fieldnames()

    current_master_text = (sample_dir / "employee_master.csv").read_text(encoding="utf-8")
    all_daily = []
    all_summary = []

    for ym, compact in [("2026-12", "202612"), ("2027-01", "202701")]:
        raw_text = (sample_dir / f"attendance_raw_{compact}.csv").read_text(encoding="utf-8")
        daily, summary, errors, next_master = process_attendance(raw_text, current_master_text, ym)
        all_daily.extend(daily)
        all_summary.extend(summary)
        current_master_text = to_csv_string(next_master, master_fields)

        print(f"=== {ym} 処理結果 ===")
        print(f"  日次明細: {len(daily)} 行 / 月次サマリー: {len(summary)} 名分 / 異常検知: {len(errors)} 件")
        for err in errors:
            print(f"    - {err}")

    (sample_dir / "attendance_daily_processed.csv").write_text(
        to_csv_string(all_daily, daily_fields), encoding="utf-8-sig"
    )
    (sample_dir / "attendance_summary_processed.csv").write_text(
        to_csv_string(all_summary, summary_fields), encoding="utf-8-sig"
    )
    print(f"統合CSV出力完了: 全 {len(all_daily)} 行 / サマリー {len(all_summary)} レコード")

if __name__ == "__main__":
    run_local_batch()
