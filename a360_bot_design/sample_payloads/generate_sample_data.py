import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)

OUTPUT_FILE = Path(__file__).parent / "attendance_raw.csv"

LAST_NAMES = ["佐藤", "鈴木", "高橋", "田中", "伊藤", "渡辺", "山本", "中村", "小林", "加藤",
              "吉田", "山田", "佐々木", "山口", "松本", "井上", "木村", "林", "斎藤", "清水",
              "山崎", "森", "池田", "橋本", "阿部", "石川", "山下", "中島", "石井", "小川"]
FIRST_NAMES = ["太郎", "花子", "一郎", "美咲", "健太", "陽菜", "翔太", "結衣", "大輔", "さくら"]

EMPLOYEES = []
for i in range(1, 31):
    emp_id = f"EMP{i:03d}"
    sep = random.choice(["　", " ", ""])
    name = f"{LAST_NAMES[i-1]}{sep}{FIRST_NAMES[i % len(FIRST_NAMES)]}"
    is_night_worker = (i % 5 == 0)
    EMPLOYEES.append((emp_id, name, is_night_worker))


def format_messy_date(d: date) -> str:
    """日付の表記ゆれ（YYYY/MM/DD, YYYY-M-D, YYYY.MM.DD）をランダムに生成"""
    pattern = random.choice([1, 2, 3])
    if pattern == 1:
        return d.strftime("%Y/%m/%d")
    elif pattern == 2:
        return f"{d.year}-{d.month}-{d.day}"
    else:
        return d.strftime("%Y.%m.%d")


def generate_csv():
    rows = []
    start_date = date(2027, 1, 1)
    # 2027年1月の祝日（1/1 元日、1/11 成人の日）と会社公休（1/4）
    national_holidays = {date(2027, 1, 1), date(2027, 1, 11)}
    company_holidays = {date(2027, 1, 4)}

    for emp_id, emp_name, is_night_worker in EMPLOYEES:
        curr = start_date
        while curr.month == 1:
            date_str = format_messy_date(curr)

            # 1. 祝日の処理（1/1, 1/11）
            if curr in national_holidays:
                if is_night_worker and random.random() < 0.25:
                    rows.append([emp_id, emp_name, date_str, "22:00", "05:30", "45", "祝日出勤"])
                else:
                    rows.append([emp_id, emp_name, date_str, "", "", "0", "祝日"])
                curr += timedelta(days=1)
                continue

            # 2. 会社公休の処理（1/4）
            if curr in company_holidays:
                rows.append([emp_id, emp_name, date_str, "", "", "0", "公休"])
                curr += timedelta(days=1)
                continue

            # 3. 土日の処理（夜勤社員の一部のみ休日出勤あり）
            if curr.weekday() >= 5:
                if is_night_worker and random.random() < 0.15:
                    rows.append([emp_id, emp_name, date_str, "22:00", "05:30", "45", "休日出勤"])
                curr += timedelta(days=1)
                continue

            # 4. 平日の処理
            rand = random.random()
            if rand < 0.08:
                rows.append([emp_id, emp_name, date_str, "", "", "0", "有給"])
            elif rand < 0.13:
                rows.append([emp_id, emp_name, date_str, "13:00", "18:00", "0", "午前休"])
            elif rand < 0.17:
                rows.append([emp_id, emp_name, date_str, "09:00", "12:00", "0", "午後休"])
            elif rand < 0.19:
                leave = random.choice(["特別休暇", "振休"])
                rows.append([emp_id, emp_name, date_str, "", "", "0", leave])
            else:
                if is_night_worker and random.random() < 0.7:
                    in_t = random.choice(["22:00", "22:30", "23:00", "23:30"])
                    out_t = random.choice(["05:30", "06:00", "07:00", "08:00"])
                    brk = random.choice(["45", "60"])
                else:
                    in_t = random.choice(["08:45", "09:00", "09:15", "10:00"])
                    out_t = random.choice(["17:30", "18:00", "18:30", "19:30", "20:00"])
                    brk = "60"
                rows.append([emp_id, emp_name, date_str, in_t, out_t, brk, ""])

            curr += timedelta(days=1)

    # 異常検知テスト用の不備データ（2027年1月・3件）
    rows.append(["EMP003", "高橋 一郎", "2027/01/15", "09:00", "", "60", ""])          # 打刻漏れ
    rows.append(["EMP012", "山田 花子", "2027-1-20", "09:00", "18:00", "60", "有給"])  # 有給矛盾
    rows.append(["EMP025", "阿部 健太", "2027/01/22", "10:00", "10:30", "60", ""])     # 休憩超過

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["emp_id", "emp_name", "work_date", "clock_in", "clock_out", "break_min", "leave_type"])
        writer.writerows(rows)

    print(f"生成完了: {OUTPUT_FILE} ({len(rows)} 行)")


if __name__ == "__main__":
    generate_csv()
