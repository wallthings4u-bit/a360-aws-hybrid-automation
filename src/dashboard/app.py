import sys
from pathlib import Path
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from src.dashboard.data_service import approve_attendance, load_daily, load_summary

# Streamlit 勤怠集計結果ビューアの画面描画と承認処理を実行する
def render_dashboard():
    st.set_page_config(page_title="勤怠集計結果ビューア", layout="wide")
    st.title("A360 × AWS 勤怠集計結果ビューア")
    st.caption("AWS Lambda で加工・集計された月次勤怠データの確認および上長承認画面（承認済データのみ A360 が給与登録を実行）")

    summary_df = load_summary()
    daily_df = load_daily()

    if summary_df.empty or daily_df.empty:
        st.warning("加工済みデータがありません。先にデータ処理を実行してください。")
        return

    # 1. 選択UI（対象年月 と 氏名）
    col_ym, col_name = st.columns([1, 2])

    available_ym = sorted(summary_df["year_month"].dropna().unique().tolist(), reverse=True)
    with col_ym:
        selected_ym = st.selectbox(
            "対象年月（年・月）",
            available_ym,
            format_func=lambda ym: f"{ym.split('-')[0]}年 {int(ym.split('-')[1])}月",
        )

    month_summary_df = summary_df[summary_df["year_month"] == selected_ym]

    with col_name:
        emp_options = [
            f"{row['emp_name']}（{row['emp_id']} / {row['department']}）[{row['approval_status']}]"
            for _, row in month_summary_df.iterrows()
        ]
        selected_emp_label = st.selectbox("氏名を選択", emp_options)

    selected_emp_id = selected_emp_label.split("（")[1].split(" / ")[0]
    emp_summary = month_summary_df[month_summary_df["emp_id"] == selected_emp_id].iloc[0]

    emp_daily = daily_df[
        (daily_df["emp_id"] == selected_emp_id) & (daily_df["year_month"] == selected_ym)
    ].drop(columns=["year_month"])

    year_str, month_str = selected_ym.split("-")

    # 2. ヘッダー・承認ステータス・承認ボタン領域
    head_col1, head_col2 = st.columns([3, 1])
    with head_col1:
        st.subheader(f"{emp_summary['emp_name']}（{emp_summary['emp_id']}）の {year_str}年{int(month_str)}月 勤務実績")

    status = str(emp_summary["approval_status"])
    approved_at = str(emp_summary["approved_at"])
    has_negative_leave = emp_summary["remaining_paid_leave"] < 0

    with head_col2:
        if status == "承認済":
            st.success(f"ステータス: **承認済**\n\n（{approved_at}）")
        else:
            st.warning("ステータス: **未承認**")
            if st.button(
                "この勤怠実績を承認する",
                key=f"approve_{selected_ym}_{selected_emp_id}",
                type="primary",
                disabled=has_negative_leave,
                use_container_width=True,
            ):
                approve_attendance(selected_ym, selected_emp_id)
                st.rerun()

    if has_negative_leave:
        st.error("有給残日数がマイナスになっているため承認できません。申請内容を確認・修正してください。")

    # 3. 個人別サマリーメトリクス
    m1, m2, m3, m4, m5, m6 = st.columns(6)
    m1.metric("出勤日数", f"{int(emp_summary['work_days'])} 日")
    m2.metric("総実働時間", f"{emp_summary['actual_work_hours']:.1f} h")
    m3.metric("通常残業", f"{emp_summary['overtime_hours']:.1f} h")
    m4.metric("深夜労働", f"{emp_summary['night_work_hours']:.1f} h")
    m5.metric("有給消化", f"{emp_summary['paid_leave_used']:.1f} 日")
    m6.metric(
        "有給残日数（更新後）",
        f"{emp_summary['remaining_paid_leave']:.1f} 日",
        delta=f"{-emp_summary['paid_leave_used']:.1f} 日" if emp_summary["paid_leave_used"] > 0 else "0.0 日",
    )

    # 4. 日次勤務明細テーブル
    st.markdown(f"#### {year_str}年{int(month_str)}月 日次勤務明細")
    if emp_daily.empty:
        st.info(f"対象月の勤務明細はありません（入社日: {emp_summary['hire_date']}）。")
    else:
        st.dataframe(emp_daily, use_container_width=True, hide_index=True)

if __name__ == "__main__":
    render_dashboard()
