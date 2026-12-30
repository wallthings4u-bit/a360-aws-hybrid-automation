#勤怠集計・有給更新・異常値検知
import csv
import io
from datetime import datetime, timedelta
from normalizer import calc_night_minutes, normalize_date, normalize_name, parse_time

PAID_LEAVE_MAP = {
    "有給": 1.0,
    "午前休": 0.5,
    "午後休": 0.5,
}
OTHER_LEAVE_SET = {"特別休暇", "振休"}
HOLIDAY_OFF_SET = {"祝日", "公休"}
HOLIDAY_WORK_SET = {"祝日出勤", "休日出勤"}

# 社員マスタCSVを読み込み辞書マップを構築する
def load_master_map(master_csv_text: str) -> dict:
    master_map = {}
    for row in csv.DictReader(io.StringIO(master_csv_text)):
        emp_id = row["emp_id"].strip()
        master_map[emp_id] = {
            "emp_name": normalize_name(row["emp_name"]),
            "department": row["department"].strip(),
            "hire_date": normalize_date(row["hire_date"]),
            "prev_paid_leave": float(row["paid_leave_balance"]),
        }
    return master_map

# 指定年月の勤怠RAWデータと社員マスタを突合・加工し、日次・月次・エラー・翌月マスタを返す
def process_attendance(raw_csv_text: str, master_csv_text: str, target_ym: str):
    master_map = load_master_map(master_csv_text)

    summary_map = {
        emp_id: {
            "year_month": target_ym,
            "emp_id": emp_id,
            "emp_name": m["emp_name"],
            "department": m["department"],
            "hire_date": m["hire_date"],
            "work_days": 0,
            "actual_work_hours": 0.0,
            "overtime_hours": 0.0,
            "night_work_hours": 0.0,
            "holiday_work_hours": 0.0,
            "overnight_count": 0,
            "paid_leave_used": 0.0,
            "prev_paid_leave": m["prev_paid_leave"],
            "remaining_paid_leave": m["prev_paid_leave"],
            "other_leave_days": 0.0,
            "approval_status": "未承認",
            "approved_at": "",
        }
        for emp_id, m in master_map.items()
    }

    daily_rows = []
    errors = []

    for line_no, row in enumerate(csv.DictReader(io.StringIO(raw_csv_text)), start=2):
        emp_id = row["emp_id"].strip()
        raw_date = row["work_date"]
        clock_in_str = row["clock_in"].strip()
        clock_out_str = row["clock_out"].strip()
        break_min = int(row["break_min"].strip() or "0")
        leave_type = row["leave_type"].strip()

        if emp_id not in master_map:
            errors.append({"year_month": target_ym, "line": line_no, "emp_id": emp_id, "reason": "社員マスタ未登録"})
            continue

        try:
            norm_date = normalize_date(raw_date)
        except ValueError as e:
            errors.append({"year_month": target_ym, "line": line_no, "emp_id": emp_id, "reason": str(e)})
            continue

        hire_date = master_map[emp_id]["hire_date"]
        if norm_date < hire_date:
            errors.append({
                "year_month": target_ym,
                "line": line_no,
                "emp_id": emp_id,
                "date": norm_date,
                "reason": f"入社日({hire_date})より前の勤怠データが存在",
            })
            continue

        clean_name = master_map[emp_id]["emp_name"]

        # 全日休暇・祝日・公休の処理
        if leave_type in {"有給"} | OTHER_LEAVE_SET | HOLIDAY_OFF_SET:
            if clock_in_str or clock_out_str:
                errors.append({
                    "year_month": target_ym,
                    "line": line_no,
                    "emp_id": emp_id,
                    "date": norm_date,
                    "reason": f"休暇区分（{leave_type}）に打刻が存在する矛盾データ",
                })
                continue

            paid_used = PAID_LEAVE_MAP.get(leave_type, 0.0)
            other_used = 1.0 if leave_type in OTHER_LEAVE_SET else 0.0
            summary_map[emp_id]["paid_leave_used"] += paid_used
            summary_map[emp_id]["other_leave_days"] += other_used

            daily_rows.append({
                "year_month": target_ym,
                "emp_id": emp_id,
                "emp_name": clean_name,
                "work_date": norm_date,
                "start_time": "",
                "end_time": "",
                "actual_work_hours": 0.0,
                "overtime_hours": 0.0,
                "night_work_hours": 0.0,
                "is_overnight": False,
                "leave_type": leave_type,
                "paid_leave_days": paid_used,
            })
            continue

        # 出勤日の打刻漏れ・時間計算処理
        if not clock_in_str or not clock_out_str:
            errors.append({
                "year_month": target_ym,
                "line": line_no,
                "emp_id": emp_id,
                "date": norm_date,
                "reason": "出勤または退勤の打刻漏れ",
            })
            continue

        base_date = datetime.strptime(norm_date, "%Y-%m-%d")
        start_dt = datetime.combine(base_date, parse_time(clock_in_str))
        end_dt = datetime.combine(base_date, parse_time(clock_out_str))

        is_overnight = end_dt <= start_dt
        if is_overnight:
            end_dt += timedelta(days=1)

        total_span_min = int((end_dt - start_dt).total_seconds() // 60)
        actual_min = total_span_min - break_min

        if actual_min <= 0:
            errors.append({
                "year_month": target_ym,
                "line": line_no,
                "emp_id": emp_id,
                "date": norm_date,
                "reason": f"休憩時間({break_min}分)が拘束時間({total_span_min}分)以上",
            })
            continue

        night_min = min(calc_night_minutes(start_dt, end_dt), actual_min)
        actual_hours = round(actual_min / 60.0, 2)
        night_hours = round(night_min / 60.0, 2)

        if leave_type in HOLIDAY_WORK_SET:
            overtime_hours = 0.0
            holiday_hours = actual_hours
        else:
            overtime_hours = round(max(0.0, actual_hours - 8.0), 2)
            holiday_hours = 0.0

        paid_used = PAID_LEAVE_MAP.get(leave_type, 0.0)

        s = summary_map[emp_id]
        s["work_days"] += 1
        s["actual_work_hours"] = round(s["actual_work_hours"] + actual_hours, 2)
        s["overtime_hours"] = round(s["overtime_hours"] + overtime_hours, 2)
        s["night_work_hours"] = round(s["night_work_hours"] + night_hours, 2)
        s["holiday_work_hours"] = round(s["holiday_work_hours"] + holiday_hours, 2)
        if is_overnight:
            s["overnight_count"] += 1
        s["paid_leave_used"] += paid_used

        daily_rows.append({
            "year_month": target_ym,
            "emp_id": emp_id,
            "emp_name": clean_name,
            "work_date": norm_date,
            "start_time": clock_in_str,
            "end_time": clock_out_str,
            "actual_work_hours": actual_hours,
            "overtime_hours": overtime_hours,
            "night_work_hours": night_hours,
            "is_overnight": is_overnight,
            "leave_type": leave_type,
            "paid_leave_days": paid_used,
        })

    # 月次有給残日数の更新と翌月繰越用マスタデータの構築
    summary_rows = []
    next_master_rows = []
    for emp_id, s in sorted(summary_map.items()):
        remaining = round(s["prev_paid_leave"] - s["paid_leave_used"], 2)
        s["remaining_paid_leave"] = remaining
        if remaining < 0:
            errors.append({
                "year_month": target_ym,
                "line": "-",
                "emp_id": emp_id,
                "date": target_ym,
                "reason": f"有給残日数不足（繰越: {s['prev_paid_leave']}日 / 申請: {s['paid_leave_used']}日）",
            })
        summary_rows.append(s)
        next_master_rows.append({
            "emp_id": emp_id,
            "emp_name": s["emp_name"],
            "department": s["department"],
            "hire_date": s["hire_date"],
            "paid_leave_balance": max(0.0, remaining),
        })

    return daily_rows, summary_rows, errors, next_master_rows
