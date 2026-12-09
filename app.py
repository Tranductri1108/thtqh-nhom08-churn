"""Dashboard phân tích rời bỏ thẻ tín dụng — 2 tab.

Chạy:  streamlit run app.py
Tab 1: Tổng quan & KPIs
Tab 2: Phân tích nguyên nhân & Tra cứu nhanh
Bộ lọc ở thanh bên trái áp dụng đồng bộ cho cả 2 tab; nút "Đặt lại bộ lọc" đưa mọi thứ về mặc định.
"""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from data_prep import (CARD_ORDER, INCOME_ORDER, INCOME_VI, TRANS_CT_LABELS,
                       churn_rate, load_data, risk_score)

# ---------- Bảng màu: chỉ 1 màu nhấn (cam đỏ) cho "Rời bỏ", còn lại là xám xanh trung tính ----------
C_CHURN = "#D9480F"
C_STAY = "#94A3B8"
C_NEUTRAL = "#334155"
COLOR_MAP = {"Rời bỏ": C_CHURN, "Ở lại": C_STAY}

st.set_page_config(page_title="Credit Card Churn — Nhóm 08", page_icon="💳", layout="wide")


@st.cache_data
def get_data() -> pd.DataFrame:
    df = load_data()
    df["Diem_rui_ro"] = risk_score(df)
    return df


df_all = get_data()
BASE_RATE = churn_rate(df_all["Churn"])

# ---------- Bộ lọc (sidebar) ----------
FILTERS = {
    "f_gender": ("Giới tính", "Gioi_tinh", ["Nam", "Nữ"]),
    "f_income": ("Thu nhập", "Income_Category", INCOME_ORDER),
    "f_card": ("Hạng thẻ", "Card_Category", CARD_ORDER),
    "f_age": ("Nhóm tuổi", "Nhom_tuoi", ["<35", "35–44", "45–54", "≥55"]),
}


def reset_filters():
    for key, (_, _, options) in FILTERS.items():
        st.session_state[key] = list(options)


for key, (_, _, options) in FILTERS.items():
    st.session_state.setdefault(key, list(options))

with st.sidebar:
    st.header("Bộ lọc")
    st.caption("Áp dụng cho cả 2 tab")
    for key, (label, _, options) in FILTERS.items():
        fmt = (lambda x: INCOME_VI.get(x, x)) if key == "f_income" else str
        st.multiselect(label, options, key=key, format_func=fmt)
    st.button("↺ Đặt lại bộ lọc", on_click=reset_filters, width="stretch")
    st.divider()
    st.caption("Nguồn: Kaggle — sakshigoyal7/credit-card-customers (10.127 khách hàng). "
               "Đã xóa 2 cột Naive_Bayes_Classifier (rò rỉ nhãn).")

mask = pd.Series(True, index=df_all.index)
for key, (_, col, _) in FILTERS.items():
    mask &= df_all[col].astype(str).isin(st.session_state[key])
df = df_all[mask]

st.title("💳 Vì sao khách hàng rời bỏ thẻ tín dụng?")
if df.empty:
    st.warning("Không có khách hàng nào khớp bộ lọc. Bấm **Đặt lại bộ lọc** ở thanh bên.")
    st.stop()
st.caption(f"Đang xem **{len(df):,}** / {len(df_all):,} khách hàng".replace(",", "."))


def rate_by(data: pd.DataFrame, col: str) -> pd.DataFrame:
    """Tỷ lệ rời bỏ (%) và số khách theo từng nhóm của cột col."""
    g = data.groupby(col, observed=True)["Churn"].agg(So_khach="size", Roi_bo="sum").reset_index()
    g["Ty_le"] = (100 * g["Roi_bo"] / g["So_khach"]).round(1)
    return g


def bar_rate(g: pd.DataFrame, col: str, title: str, xlabel: str, highlight_over: float | None = None):
    """Biểu đồ cột tỷ lệ rời bỏ; cột vượt ngưỡng được tô màu nhấn, có đường tham chiếu = tỷ lệ chung."""
    thr = BASE_RATE if highlight_over is None else highlight_over
    colors = [C_CHURN if v > thr else C_STAY for v in g["Ty_le"]]
    fig = go.Figure(go.Bar(
        x=g[col].astype(str), y=g["Ty_le"], marker_color=colors,
        text=[f"{v:.1f}%" for v in g["Ty_le"]], textposition="outside",
        customdata=g["So_khach"],
        hovertemplate="%{x}<br>Tỷ lệ rời bỏ: %{y:.1f}%<br>Số khách: %{customdata:,}<extra></extra>",
    ))
    fig.add_hline(y=BASE_RATE, line_dash="dash", line_color=C_NEUTRAL)
    fig.update_layout(title=dict(text=f"{title}<br><sup>Nét đứt = trung bình chung {BASE_RATE}%</sup>"),
                      xaxis_title=xlabel, yaxis_title="Tỷ lệ rời bỏ (%)",
                      yaxis_range=[0, max(g["Ty_le"].max() * 1.2, BASE_RATE * 1.5)],
                      height=360, margin=dict(t=50, b=40, l=40, r=10), plot_bgcolor="white")
    fig.update_yaxes(gridcolor="#E2E8F0")
    return fig


tab1, tab2 = st.tabs(["📊 Tab 1 · Tổng quan & KPIs", "🔍 Tab 2 · Nguyên nhân & Tra cứu nhanh"])

# =====================================================================
# TAB 1 — TỔNG QUAN & KPIs
# =====================================================================
with tab1:
    rate = churn_rate(df["Churn"])
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Số khách hàng", f"{len(df):,}".replace(",", "."))
    k2.metric("Tỷ lệ rời bỏ", f"{rate}%",
              delta=f"{rate - BASE_RATE:+.1f} điểm so với toàn bộ", delta_color="inverse")
    k3.metric("Số giao dịch TB / năm",
              f"{df['Total_Trans_Ct'].mean():.1f}",
              help="Trung bình Total_Trans_Ct trong 12 tháng")
    k4.metric("% khách dư nợ quay vòng = 0",
              f"{100 * (df['Total_Revolving_Bal'] == 0).mean():.1f}%",
              help="Khách không dùng tính năng trả chậm của thẻ → gắn bó thấp")

    c1, c2 = st.columns([1, 2])
    with c1:
        cnt = df["Trang_thai"].value_counts().reindex(["Rời bỏ", "Ở lại"]).fillna(0)
        fig = go.Figure(go.Pie(labels=cnt.index, values=cnt.values, hole=0.6,
                               marker_colors=[C_CHURN, C_STAY], sort=False,
                               textinfo="percent", hovertemplate="%{label}: %{value:,} khách<extra></extra>"))
        fig.update_layout(title="Cơ cấu khách hàng", height=360, showlegend=True,
                          margin=dict(t=50, b=10, l=10, r=10),
                          annotations=[dict(text=f"{int(cnt['Rời bỏ']):,}<br>rời bỏ".replace(",", "."),
                                            showarrow=False, font_size=16)])
        st.plotly_chart(fig, width="stretch")
    with c2:
        g = rate_by(df, "Nhom_so_GD")
        st.plotly_chart(bar_rate(g, "Nhom_so_GD", "Giao dịch càng ít, rời bỏ càng cao",
                                 "Số giao dịch trong 12 tháng"), width="stretch")

    st.subheader("Nhân khẩu học gần như KHÔNG phân biệt được người rời bỏ")
    d1, d2, d3 = st.columns(3)
    g = rate_by(df, "Gioi_tinh")
    d1.plotly_chart(bar_rate(g, "Gioi_tinh", "Theo giới tính", "", highlight_over=100),
                    width="stretch")
    g = rate_by(df, "Income_Category")
    g["Income_Category"] = g["Income_Category"].map(INCOME_VI)
    d2.plotly_chart(bar_rate(g, "Income_Category", "Theo thu nhập", "", highlight_over=100),
                    width="stretch")
    g = rate_by(df, "Nhom_tuoi")
    d3.plotly_chart(bar_rate(g, "Nhom_tuoi", "Theo nhóm tuổi", "", highlight_over=100),
                    width="stretch")
    st.info("Các nhóm nhân khẩu học chỉ dao động quanh mức trung bình (khoảng 13–18%). "
            "Nguyên nhân nằm ở **hành vi sử dụng thẻ** → xem Tab 2.")

# =====================================================================
# TAB 2 — NGUYÊN NHÂN & TRA CỨU NHANH
# =====================================================================
with tab2:
    st.subheader("1. Biểu đồ đa biến: số lần × số tiền giao dịch")
    sample = df.sample(min(len(df), 4000), random_state=42) if len(df) > 4000 else df
    fig = px.scatter(sample, x="Total_Trans_Ct", y="Total_Trans_Amt", color="Trang_thai",
                     color_discrete_map=COLOR_MAP, opacity=0.55,
                     category_orders={"Trang_thai": ["Ở lại", "Rời bỏ"]},
                     hover_data={"CLIENTNUM": True, "Total_Revolving_Bal": True,
                                 "Contacts_Count_12_mon": True},
                     labels={"Total_Trans_Ct": "Số giao dịch / 12 tháng",
                             "Total_Trans_Amt": "Tổng tiền giao dịch ($)", "Trang_thai": ""})
    fig.add_vline(x=60, line_dash="dash", line_color=C_NEUTRAL,
                  annotation_text="Ngưỡng 60 giao dịch", annotation_position="top right")
    fig.update_layout(height=430, plot_bgcolor="white", margin=dict(t=30, b=40, l=40, r=10),
                      legend=dict(orientation="h", y=1.08))
    fig.update_xaxes(gridcolor="#E2E8F0")
    fig.update_yaxes(gridcolor="#E2E8F0")
    st.plotly_chart(fig, width="stretch")
    if len(df) > 4000:
        st.caption("Hiển thị mẫu ngẫu nhiên 4.000 điểm để dashboard chạy mượt; mọi con số khác tính trên toàn bộ dữ liệu đã lọc.")

    a1, a2, a3 = st.columns(3)
    g = rate_by(df, "Co_du_no")
    a1.plotly_chart(bar_rate(g, "Co_du_no", "Dư nợ quay vòng", ""), width="stretch")
    g = rate_by(df, "Contacts_Count_12_mon")
    a2.plotly_chart(bar_rate(g, "Contacts_Count_12_mon", "Số lần liên hệ ngân hàng",
                             "Số lần / 12 tháng"), width="stretch")
    g = rate_by(df, "Total_Relationship_Count")
    a3.plotly_chart(bar_rate(g, "Total_Relationship_Count", "Số sản phẩm đang dùng",
                             "Số sản phẩm"), width="stretch")

    st.subheader("2. Ma trận: số lần liên hệ × số tháng không hoạt động")
    pv = df.pivot_table(index="Contacts_Count_12_mon", columns="Months_Inactive_12_mon",
                        values="Churn", aggfunc=["mean", "size"], observed=True)
    rate_m = (100 * pv["mean"]).round(0)
    size_m = pv["size"].fillna(0).astype(int)
    rate_m = rate_m.where(size_m >= 30)  # ô có < 30 khách: để trống, tránh kết luận từ mẫu quá nhỏ
    fig = px.imshow(rate_m, text_auto=".0f", color_continuous_scale=["#F8FAFC", "#FDBA74", C_CHURN],
                    labels=dict(x="Số tháng không hoạt động", y="Số lần liên hệ", color="% rời bỏ"),
                    aspect="auto")
    fig.update_layout(height=380, margin=dict(t=20, b=40, l=40, r=10))
    st.plotly_chart(fig, width="stretch")
    st.caption("Ô trống = nhóm có dưới 30 khách, không đủ tin cậy để kết luận.")

    st.subheader("3. Tra cứu nhanh khách hàng cần giữ chân")
    st.markdown(
        "**Điểm cảnh báo (0–4)**, mỗi điều kiện đúng được +1 điểm: "
        "giao dịch < 60 lần/năm · dư nợ quay vòng = 0 · liên hệ ngân hàng ≥ 4 lần · "
        "số giao dịch Q4/Q1 < 0,6.")
    rs = df.groupby("Diem_rui_ro")["Churn"].agg(So_khach="size", Ty_le="mean").reset_index()
    rs["Ty_le"] = (100 * rs["Ty_le"]).round(1)
    rs_cols = st.columns(len(rs))
    for col, (_, row) in zip(rs_cols, rs.iterrows()):
        col.metric(f"Điểm {int(row.Diem_rui_ro)}", f"{row.Ty_le}% rời bỏ",
                   f"{int(row.So_khach):,} khách".replace(",", "."), delta_color="off")

    f1, f2, f3 = st.columns([1, 1, 2])
    min_score = f1.slider("Điểm cảnh báo tối thiểu", 0, 4, 3)
    only_active = f2.toggle("Chỉ khách đang ở lại", value=True,
                            help="Danh sách hành động: khách chưa rời bỏ nhưng có điểm cao")
    search = f3.text_input("Tìm theo mã khách hàng (CLIENTNUM)", placeholder="VD: 768805383")

    view = df[df["Diem_rui_ro"] >= min_score]
    if only_active:
        view = view[view["Churn"] == 0]
    if search.strip():
        view = df[df["CLIENTNUM"].astype(str).str.contains(search.strip())]
    show = view[["CLIENTNUM", "Trang_thai", "Diem_rui_ro", "Total_Trans_Ct", "Total_Trans_Amt",
                 "Total_Revolving_Bal", "Contacts_Count_12_mon", "Months_Inactive_12_mon",
                 "Total_Ct_Chng_Q4_Q1", "Card_Category", "Income_Category"]].rename(columns={
        "Trang_thai": "Trạng thái", "Diem_rui_ro": "Điểm CB", "Total_Trans_Ct": "Số GD",
        "Total_Trans_Amt": "Tiền GD ($)", "Total_Revolving_Bal": "Dư nợ QV ($)",
        "Contacts_Count_12_mon": "Liên hệ", "Months_Inactive_12_mon": "Tháng ngừng HĐ",
        "Total_Ct_Chng_Q4_Q1": "GD Q4/Q1", "Card_Category": "Hạng thẻ", "Income_Category": "Thu nhập"})
    show = show.sort_values(["Điểm CB", "Số GD"], ascending=[False, True])
    st.caption(f"{len(show):,} khách hàng".replace(",", "."))
    st.dataframe(show, width="stretch", hide_index=True, height=320,
                 column_config={"Điểm CB": st.column_config.ProgressColumn(
                     "Điểm CB", min_value=0, max_value=4, format="%d")})
    st.download_button("⬇ Tải danh sách (CSV)", show.to_csv(index=False).encode("utf-8-sig"),
                       "danh_sach_khach_can_giu_chan.csv", "text/csv")
