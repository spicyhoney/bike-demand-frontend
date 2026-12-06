"""Upload a CSV to the backend and display the returned summary."""

import os

import altair as alt
import requests
import streamlit as st

WEATHER = {1: "晴朗或少雲", 2: "霧或多雲", 3: "小雨或小雪", 4: "強降水或霧雪"}
DAY_TYPES = ["工作日", "非工作日"]


def request_analysis(backend_url: str, filename: str, content: bytes) -> dict:
    try:
        response = requests.post(
            f"{backend_url.rstrip('/')}/predict",
            files={"file": (filename, content, "text/csv")},
            timeout=(3, 20),
        )
    except requests.RequestException as error:
        raise ValueError("無法連線到分析服務。請確認後端已啟動，再試一次。") from error

    try:
        payload = response.json()
    except ValueError as error:
        raise ValueError("分析服務回傳了無法讀取的結果。") from error
    if not response.ok:
        detail = payload.get("detail") if isinstance(payload, dict) else None
        if isinstance(detail, str):
            raise ValueError(detail)
        raise ValueError(f"分析服務回傳 HTTP {response.status_code}。請檢查 CSV 後再試。")
    return payload


def show_analysis(result: dict) -> None:
    st.caption(f"{result['start_date']} 至 {result['end_date']}")
    days, total, average = st.columns(3)
    days.metric("觀測天數", f"{result['days']:,} 天")
    total.metric("總租借量", f"{result['total_rentals']:,} 次")
    average.metric("日均租借量", f"{result['average_rentals']:,.1f} 次")

    rows = [
        {
            "天氣": WEATHER[group["weather_code"]],
            "日別": DAY_TYPES[0 if group["working_day"] else 1],
            "觀測天數": group["days"],
            "總租借量": group["total_rentals"],
            "日均租借量": group["average_rentals"],
        }
        for group in result["groups"]
    ]
    chart = (
        alt.Chart(alt.Data(values=[row for row in rows if row["觀測天數"]]))
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X("天氣:N", sort=list(WEATHER.values()), title=None, axis=alt.Axis(labelAngle=0)),
            xOffset=alt.XOffset("日別:N", sort=DAY_TYPES),
            y=alt.Y("日均租借量:Q", title="平均每天租借次數"),
            color=alt.Color(
                "日別:N",
                scale=alt.Scale(domain=DAY_TYPES, range=["#117b73", "#4658b4"]),
                legend=alt.Legend(title=None, orient="top"),
            ),
            tooltip=[
                alt.Tooltip("天氣:N"),
                alt.Tooltip("日別:N"),
                alt.Tooltip("觀測天數:Q", format=",d"),
                alt.Tooltip("日均租借量:Q", format=",.1f"),
            ],
        )
        .properties(height=300)
    )
    st.subheader("不同天氣下的日均租借量")
    st.altair_chart(chart, width="stretch")
    st.caption("平均值依上傳期間的觀測日計算。樣本日數越少，結果越容易受單日影響。")

    st.subheader("各組觀測明細")
    st.dataframe(
        rows,
        width="stretch",
        hide_index=True,
        column_config={"日均租借量": st.column_config.NumberColumn(format="%.1f")},
    )
    st.caption("觀測天數為 0 的組別沒有可計算的租借量。")


def main() -> None:
    st.set_page_config(page_title="共享單車需求分析", layout="wide")
    st.title("共享單車需求分析")
    st.write("上傳全市的每日租借 CSV，比較工作日和非工作日在不同天氣下的租借量，作為備車與排班的參考。")
    backend_url = os.environ.get("BACKEND_URL", "").strip()
    if not backend_url:
        st.error("請在啟動前端時設定 BACKEND_URL。")
        return

    upload = st.file_uploader("每日租借 CSV", type=["csv"], help="每個日期一列，使用 UTF-8 編碼。")
    if upload is None:
        st.caption("需要四個欄位：dteday、workingday、weathersit、cnt。")
        return

    try:
        with st.spinner("正在分析租借紀錄…"):
            result = request_analysis(backend_url, upload.name, upload.getvalue())
    except ValueError as error:
        st.error(str(error))
        return
    show_analysis(result)


if __name__ == "__main__":
    main()
