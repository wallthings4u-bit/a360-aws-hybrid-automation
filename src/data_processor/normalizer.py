#正規化・時間計算ヘルパー

import re
from datetime import datetime, time, timedelta

# 全角・半角スペースを除去して社員氏名を正規化する
def normalize_name(name: str) -> str:
    return re.sub(r"[\s\u3000]+", "", name.strip())

# 表記ゆれのある日付文字列を YYYY-MM-DD 形式に統一する
def normalize_date(date_str: str) -> str:
    cleaned = date_str.strip().replace("/", "-").replace(".", "-")
    parts = cleaned.split("-")
    if len(parts) != 3:
        raise ValueError(f"不正な日付フォーマット: {date_str}")
    year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
    return f"{year:04d}-{month:02d}-{day:02d}"

# HH:MM 形式の文字列を time オブジェクトへ変換する
def parse_time(time_str: str) -> time:
    h, m = map(int, time_str.strip().split(":"))
    return time(h, m)

# 22:00〜翌05:00 の深夜時間帯に該当する勤務分数（休憩控除前）を算出する
def calc_night_minutes(start_dt: datetime, end_dt: datetime) -> int:
    night_mins = 0
    curr = start_dt
    while curr < end_dt:
        if curr.hour >= 22 or curr.hour < 5:
            night_mins += 1
        curr += timedelta(minutes=1)
    return night_mins

# S3オブジェクトキーから対象年と対象月（YYYY, MM）を抽出する
def extract_year_month_from_key(object_key: str) -> tuple[str, str]:
    match = re.search(r"(\d{4})[/\-_]?(\d{2})", object_key)
    if not match:
        raise ValueError(f"オブジェクトキーから年月を特定できません: {object_key}")
    return match.group(1), match.group(2)

# 前月（YYYY, MM）のタプルを算出する
def get_prev_year_month(year: str, month: str) -> tuple[str, str]:
    y, m = int(year), int(month)
    if m == 1:
        return f"{y - 1:04d}", "12"
    return f"{y:04d}", f"{m - 1:02d}"
