import calendar
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)

BASE_DIR = Path(__file__).parent
OUTPUT_MASTER_FILE = BASE_DIR / "employee_master.csv"

LAST_NAMES = ["佐藤", "鈴木", "高橋", "田中", "伊藤", "渡辺", "山本", "中村", "小林", "加藤",
              "吉田", "山田", "佐々木", "山口", "松本", "井上", "木村", "林", "斎藤", "清水",
              "山崎", "森", "池田", "橋本", "阿部", "石川", "山下", "中島", "石井", "小川"]
FIRST_NAMES = ["太郎", "花子", "一郎", "美咲", "健太", "陽菜", "翔太", "結衣", "大輔", "さくら"]
DEPARTMENTS = ["営業部", "開発部", "運用部", "人事総務部", "経理部"]

EMPLOYEES = []
for i in range(1, 31):
    emp_id = f"EMP{i:03d}"
    clean_name = f"{LAST_NAMES[i-1]}{FIRST_NAMES[i % len(FIRST_NAMES)]}"
    sep = random.choice(["　", " ", ""])
    messy_name = f"{LAST_NAMES[i-1]}{sep}{FIRST_NAMES[i % len(FIRST_NAMES)]}"
    dept = DEPARTMENTS[i % len(DEPARTMENTS)]
    is_night_worker = (i % 5 == 0)
    hire_date = "2025-04-01"
    # EMP007は12月開始時点で1.5日（12月に1日使って1月繰越0.5日→1月に1日使って残不足エラーにする）
    if emp_id == "EMP007":
        paid_leave_balance = 1.5
    else:
        paid_leave_balance = random.choice([5.0, 7.5, 10.0, 12.0, 14.5, 16.0, 18.0, 20.0])
    EMPLOYEES.append((emp_id, clean_name, messy_name, dept, hire_date, is_night_worker, paid_leave_balance))

# 31人目：2027年1月15日途中入社の新規社員（12月は未入社）
EMPLOYEES.append(("EMP031", "森本颯太", "森本　颯太", "開発部", "2027-01-15", False, 0.0))

def format_messy_date(d: date) -> str:
    """日付の表記ゆれ（YYYY/MM/DD, YYYY-M-D, YYYY.MM.DD）をランダムに生成"""
    pattern = random.choice([1, 2, 3])
    if pattern == 1:
        return d.strftime("%Y/%m/%d")
    elif pattern == 2:
        return f"{d.year}-{d.month}-{d.day}"
    else:
        return d.strftime("%Y.%m.%d")

def generate_month_csv(year: int, month: int, national_holidays: set, company_holidays: set):
    out_file = BASE_DIR / f"attendance_raw_{year}{month:02d}.csv"
    last_day = calendar.monthrange(year, month)[1]
    start_date = date(year, month, 1)
    end_date = date(year, month, last_day)

    rows = []
    for emp_id, _, messy_name, _, hire_date_str, is_night_worker, _ in EMPLOYEES:
        hire_dt = date.fromisoformat(hire_date_str)
        curr = start_date
        while curr <= end_date:
            # 入社日より前の日付は勤務データを作成しない
            if curr < hire_dt:
                curr += timedelta(days=1)
                continue

            date_str = format_messy_date(curr)

            # 1. 祝日の処理
            if curr in national_holidays:
                if is_night_worker and random.random() < 0.25:
                    rows.append([emp_id, messy_name, date_str, "22:00", "05:30", "45", "祝日出勤"])
                else:
                    rows.append([emp_id, messy_name, date_str, "", "", "0", "祝日"])
                curr += timedelta(days=1)
                continue

            # 2. 会社公休（年末年始等）の処理
            if curr in company_holidays:
                if is_night_worker and random.random() < 0.15:
                    rows.append([emp_id, messy_name, date_str, "22:00", "05:30", "45", "休日出勤"])
                else:
                    rows.append([emp_id, messy_name, date_str, "", "", "0", "公休"])
                curr += timedelta(days=1)
                continue

            # 3. 土日の処理
            if curr.weekday() >= 5:
                if is_night_worker and random.random() < 0.15:
                    rows.append([emp_id, messy_name, date_str, "22:00", "05:30", "45", "休日出勤"])
                curr += timedelta(days=1)
                continue

            # EMP007 の有給シナリオ（12/10に1日消化、1/15に1日消化して残不足にする）
            if emp_id == "EMP007":
                if curr in {date(2026, 12, 10), date(2027, 1, 15)}:
                    rows.append([emp_id, messy_name, date_str, "", "", "0", "有給"])
                else:
                    rows.append([emp_id, messy_name, date_str, "09:00", "18:00", "60", ""])
                curr += timedelta(days=1)
                continue

            # 途中入社 EMP031 は通常勤務のみ
            if emp_id == "EMP031":
                rows.append([emp_id, messy_name, date_str, "09:00", "18:00", "60", ""])
                curr += timedelta(days=1)
                continue

            # 4. 一般社員の平日ランダム勤務
            rand = random.random()
            if rand < 0.06:
                rows.append([emp_id, messy_name, date_str, "", "", "0", "有給"])
            elif rand < 0.11:
                rows.append([emp_id, messy_name, date_str, "13:00", "18:00", "0", "午前休"])
            elif rand < 0.15:
                rows.append([emp_id, messy_name, date_str, "09:00", "12:00", "0", "午後休"])
            elif rand < 0.17:
                leave = random.choice(["特別休暇", "振休"])
                rows.append([emp_id, messy_name, date_str, "", "", "0", leave])
            else:
                if is_night_worker and random.random() < 0.7:
                    in_t = random.choice(["22:00", "22:30", "23:00", "23:30"])
                    out_t = random.choice(["05:30", "06:00", "07:00", "08:00"])
                    brk = random.choice(["45", "60"])
                else:
                    in_t = random.choice(["08:45", "09:00", "09:15", "10:00"])
                    out_t = random.choice(["17:30", "18:00", "18:30", "19:30", "20:00"])
                    brk = "60"
                rows.append([emp_id, messy_name, date_str, in_t, out_t, brk, ""])

            curr += timedelta(days=1)

    # 月ごとの異常検知テスト用不備データを混入
    if (year, month) == (2026, 12):
        rows.append(["EMP004", "田中 美咲", "2026/12/14", "09:00", "", "60", ""])          # 打刻漏れ
        rows.append(["EMP015", "松本 さくら", "2026-12-18", "10:00", "10:30", "60", ""])   # 休憩超過
    elif (year, month) == (2027, 1):
        rows.append(["EMP003", "高橋 一郎", "2027/01/15", "09:00", "", "60", ""])          # 打刻漏れ
        rows.append(["EMP012", "山田 花子", "2027-1-20", "09:00", "18:00", "60", "有給"])  # 有給矛盾
        rows.append(["EMP025", "阿部 健太", "2027/01/22", "10:00", "10:30", "60", ""])     # 休憩超過
        rows.append(["EMP099", "新規 未登録", "2027/01/18", "09:00", "18:00", "60", ""])   # マスタ未登録

    with open(out_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["emp_id", "emp_name", "work_date", "clock_in", "clock_out", "break_min", "leave_type"])
        writer.writerows(rows)

    print(f"生成完了: {out_file.name} ({len(rows)} 行)")

def main():
    # 初期社員マスタ出力（2026年12月開始時点の有給残日数）
    with open(OUTPUT_MASTER_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["emp_id", "emp_name", "department", "hire_date", "paid_leave_balance"])
        for emp_id, clean_name, _, dept, hire_date, _, balance in EMPLOYEES:
            writer.writerow([emp_id, clean_name, dept, hire_date, balance])
    print(f"生成完了: {OUTPUT_MASTER_FILE.name} ({len(EMPLOYEES)} 名分)")

    # 2026年12月（年末会社公休: 12/29〜12/31）
    generate_month_csv(
        year=2026,
        month=12,
        national_holidays=set(),
        company_holidays={date(2026, 12, 29), date(2026, 12, 30), date(2026, 12, 31)},
    )

    # 2027年1月（祝日: 1/1元日・1/11成人の日、会社公休: 1/4）
    generate_month_csv(
        year=2027,
        month=1,
        national_holidays={date(2027, 1, 1), date(2027, 1, 11)},
        company_holidays={date(2027, 1, 4)},
    )

if __name__ == "__main__":
    main()
