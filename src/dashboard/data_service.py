from datetime import datetime
from pathlib import Path
import pandas as pd

SAMPLE_DIR = Path(__file__).resolve().parents[2] / "a360_bot_design" / "sample_payloads"
DAILY_PATH = SAMPLE_DIR / "attendance_daily_processed.csv"
SUMMARY_PATH = SAMPLE_DIR / "attendance_summary_processed.csv"

# 加工済みの月次サマリーCSVを読み込む
def load_summary() -> pd.DataFrame:
    if not SUMMARY_PATH.exists():
        return pd.DataFrame()
    df = pd.read_csv(SUMMARY_PATH, encoding="utf-8-sig")
    if "approval_status" not in df.columns:
        df["approval_status"] = "未承認"
    if "approved_at" not in df.columns:
        df["approved_at"] = ""
    df["approved_at"] = df["approved_at"].fillna("")
    return df

# 加工済みの日次勤務明細CSVを読み込む
def load_daily() -> pd.DataFrame:
    if not DAILY_PATH.exists():
        return pd.DataFrame()
    return pd.read_csv(DAILY_PATH, encoding="utf-8-sig")

# 指定された対象年月・社員IDの勤怠サマリーを「承認済」に更新して保存する
def approve_attendance(year_month: str, emp_id: str) -> str:
    df = load_summary()
    mask = (df["year_month"] == year_month) & (df["emp_id"] == emp_id)
    if not mask.any():
        raise ValueError("対象の勤怠サマリーが見つかりません。")

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    df.loc[mask, "approval_status"] = "承認済"
    df.loc[mask, "approved_at"] = now_str
    df.to_csv(SUMMARY_PATH, index=False, encoding="utf-8-sig")
    return now_str
