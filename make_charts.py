"""Xuất biểu đồ tĩnh (PNG) và các con số chính dùng cho Slide + Báo cáo tóm tắt.

Chạy:  python make_charts.py   -> tạo thư mục charts/ và file charts/stats.json
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from data_prep import INCOME_VI, churn_rate, load_data, risk_score

OUT = Path(__file__).resolve().parent / "charts"
OUT.mkdir(exist_ok=True)

C_CHURN, C_STAY, C_TEXT, C_GRID = "#D9480F", "#94A3B8", "#334155", "#E2E8F0"
plt.rcParams.update({
    "font.family": "Arial", "font.size": 13, "axes.edgecolor": C_GRID, "axes.labelcolor": C_TEXT,
    "xtick.color": C_TEXT, "ytick.color": C_TEXT, "axes.spines.top": False,
    "axes.spines.right": False, "axes.titleweight": "bold", "axes.titlesize": 15,
    "axes.titlecolor": C_TEXT, "figure.dpi": 200,
})

df = load_data()
df["Diem"] = risk_score(df)
BASE = churn_rate(df["Churn"])


def rate_by(col):
    g = df.groupby(col, observed=True)["Churn"].agg(n="size", k="sum").reset_index()
    g["r"] = 100 * g["k"] / g["n"]
    return g


def bar(ax, labels, rates, ns=None, thr=BASE, show_n=True, color_all=None):
    colors = [color_all or (C_CHURN if r > thr else C_STAY) for r in rates]
    bars = ax.bar([str(x) for x in labels], rates, color=colors, width=0.65)
    for b, r, n in zip(bars, rates, ns if ns is not None else [None] * len(rates)):
        txt = f"{r:.1f}%".replace(".", ",") + (f"\n(n={n:,})".replace(",", ".") if (show_n and n is not None) else "")
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + max(rates) * 0.02, txt,
                ha="center", va="bottom", fontsize=11, color=C_TEXT)
    ax.axhline(BASE, ls="--", lw=1.2, color=C_TEXT)
    ax.text(0.99, 0.99, f"- - -  Trung bình {BASE}%".replace(".", ","), transform=ax.transAxes,
            va="top", ha="right", fontsize=10, color=C_TEXT)
    ax.set_ylim(0, max(max(rates) * 1.28, BASE * 1.6))
    ax.yaxis.grid(True, color=C_GRID)
    ax.set_axisbelow(True)
    ax.set_ylabel("Tỷ lệ rời bỏ (%)")


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / f"{name}.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


# 1. Donut cơ cấu
fig, ax = plt.subplots(figsize=(4.5, 4.5))
k = int(df["Churn"].sum())
ax.pie([k, len(df) - k], colors=[C_CHURN, C_STAY], startangle=90, counterclock=False,
       wedgeprops=dict(width=0.32, edgecolor="white"))
ax.text(0, 0.08, f"{BASE}%".replace(".", ","), ha="center", fontsize=30, fontweight="bold", color=C_CHURN)
ax.text(0, -0.22, f"{k:,} / {len(df):,}\nkhách rời bỏ".replace(",", "."), ha="center", fontsize=12, color=C_TEXT)
save(fig, "01_donut")

# 2. Nhân khẩu học (3 biểu đồ nhỏ, cùng thang đo, cùng màu xám -> không có nhóm nào nổi bật)
fig, axes = plt.subplots(1, 3, figsize=(12, 4), sharey=True)
for ax, col, title, mp in [(axes[0], "Gioi_tinh", "Giới tính", None),
                           (axes[1], "Income_Category", "Thu nhập", INCOME_VI),
                           (axes[2], "Nhom_tuoi", "Nhóm tuổi", None)]:
    g = rate_by(col)
    labels = g[col].map(mp) if mp else g[col]
    bar(ax, labels, g["r"].tolist(), g["n"].tolist(), show_n=False, color_all=C_STAY)
    ax.set_title(title)
    ax.set_ylim(0, 30)
    ax.tick_params(axis="x", labelsize=10, rotation=30 if col == "Income_Category" else 0)
for ax in axes[1:]:
    ax.set_ylabel("")
save(fig, "02_demographics")

# 3. Số giao dịch
g = rate_by("Nhom_so_GD")
fig, ax = plt.subplots(figsize=(8, 4.5))
bar(ax, g["Nhom_so_GD"], g["r"].tolist(), g["n"].tolist())
ax.set_xlabel("Số giao dịch trong 12 tháng (Total_Trans_Ct)")
save(fig, "03_trans_ct")

# 4. Scatter đa biến
fig, ax = plt.subplots(figsize=(9, 5))
for lab, c, a, z in [("Ở lại", C_STAY, 0.35, 1), ("Rời bỏ", C_CHURN, 0.55, 2)]:
    s = df[df["Trang_thai"] == lab]
    ax.scatter(s["Total_Trans_Ct"], s["Total_Trans_Amt"], s=6, c=c, alpha=a, label=lab, zorder=z, lw=0)
ax.axvline(60, ls="--", color=C_TEXT, lw=1.2)
ax.text(61, df["Total_Trans_Amt"].max() * 0.95, "60 giao dịch", fontsize=11, color=C_TEXT)
ax.set_xlabel("Số giao dịch / 12 tháng")
ax.set_ylabel("Tổng tiền giao dịch ($)")
ax.legend(frameon=False, markerscale=4, loc="upper left")
ax.grid(color=C_GRID)
ax.set_axisbelow(True)
save(fig, "04_scatter")

# 5. Dư nợ quay vòng
g = rate_by("Co_du_no")
fig, ax = plt.subplots(figsize=(5.5, 4.5))
bar(ax, g["Co_du_no"], g["r"].tolist(), g["n"].tolist())
save(fig, "05_revolving")

# 6. Số lần liên hệ
g = rate_by("Contacts_Count_12_mon")
fig, ax = plt.subplots(figsize=(8, 4.5))
bar(ax, g["Contacts_Count_12_mon"], g["r"].tolist(), g["n"].tolist())
ax.set_xlabel("Số lần liên hệ ngân hàng trong 12 tháng")
save(fig, "06_contacts")

# 7. Số sản phẩm
g = rate_by("Total_Relationship_Count")
fig, ax = plt.subplots(figsize=(7, 4.5))
bar(ax, g["Total_Relationship_Count"], g["r"].tolist(), g["n"].tolist())
ax.set_xlabel("Số sản phẩm đang dùng tại ngân hàng")
save(fig, "07_products")

# 8. Biến động giao dịch Q4/Q1
df["Nhom_Q4Q1"] = pd.cut(df["Total_Ct_Chng_Q4_Q1"], [0, 0.4, 0.5, 0.6, 0.7, 0.8, 1.0, 10],
                         labels=["<0,4", "0,4–0,5", "0,5–0,6", "0,6–0,7", "0,7–0,8", "0,8–1", "≥1"],
                         right=False)
g = rate_by("Nhom_Q4Q1")
fig, ax = plt.subplots(figsize=(8, 4.5))
bar(ax, g["Nhom_Q4Q1"], g["r"].tolist(), g["n"].tolist())
ax.set_xlabel("Số giao dịch Q4 / Q1 (Total_Ct_Chng_Q4_Q1)")
save(fig, "08_q4q1")

# 9. Điểm cảnh báo
g = rate_by("Diem")
fig, ax = plt.subplots(figsize=(8, 4.5))
bar(ax, g["Diem"], g["r"].tolist(), g["n"].tolist())
ax.set_xlabel("Điểm cảnh báo (số tín hiệu xấu, 0–4)")
save(fig, "09_risk")

# ---------- Con số chính ----------
def seg(m):
    return {"n": int(m.sum()), "churn": int(df.loc[m, "Churn"].sum()),
            "rate": churn_rate(df.loc[m, "Churn"]),
            "share_of_churners": round(100 * df.loc[m, "Churn"].sum() / df["Churn"].sum(), 1)}


churners = df[df["Churn"] == 1]
stats = {
    "n": len(df), "churn_n": k, "churn_rate": BASE,
    "avg_trans_ct": round(df["Total_Trans_Ct"].mean(), 1),
    "avg_trans_ct_churn": round(churners["Total_Trans_Ct"].mean(), 1),
    "avg_trans_ct_stay": round(df.loc[df.Churn == 0, "Total_Trans_Ct"].mean(), 1),
    "pct_zero_bal": round(100 * (df["Total_Revolving_Bal"] == 0).mean(), 1),
    "avg_contacts": round(df["Contacts_Count_12_mon"].mean(), 2),
    "avg_trans_amt_churn": round(churners["Total_Trans_Amt"].mean()),
    "trans_lt60": seg(df["Total_Trans_Ct"] < 60),
    "trans_ge60": seg(df["Total_Trans_Ct"] >= 60),
    "trans_ge80": seg(df["Total_Trans_Ct"] >= 80),
    "zero_bal": seg(df["Total_Revolving_Bal"] == 0),
    "pos_bal": seg(df["Total_Revolving_Bal"] > 0),
    "contacts_ge4": seg(df["Contacts_Count_12_mon"] >= 4),
    "contacts_le1": seg(df["Contacts_Count_12_mon"] <= 1),
    "contacts_6": seg(df["Contacts_Count_12_mon"] == 6),
    "products_le2": seg(df["Total_Relationship_Count"] <= 2),
    "products_ge4": seg(df["Total_Relationship_Count"] >= 4),
    "q4q1_lt05": seg(df["Total_Ct_Chng_Q4_Q1"] < 0.5),
    "q4q1_ge07": seg(df["Total_Ct_Chng_Q4_Q1"] >= 0.7),
    "risk_ge3": seg(df["Diem"] >= 3),
    "risk_ge2": seg(df["Diem"] >= 2),
    "risk_0": seg(df["Diem"] == 0),
    "risk_ge3_active": int(((df["Diem"] >= 3) & (df["Churn"] == 0)).sum()),
    "risk_ge2_active": int(((df["Diem"] >= 2) & (df["Churn"] == 0)).sum()),
    "platinum_n": int((df["Card_Category"] == "Platinum").sum()),
    "unknown_edu_pct": round(100 * (df["Education_Level"] == "Unknown").mean(), 1),
    "unknown_income_pct": round(100 * (df["Income_Category"] == "Unknown").mean(), 1),
    "corr_churn": df.select_dtypes("number").drop(columns=["CLIENTNUM"]).corr()["Churn"]
    .drop("Churn").round(3).sort_values().to_dict(),
}
(OUT / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({k: v for k, v in stats.items() if k != "corr_churn"}, ensure_ascii=False, indent=1))
