"""Làm sạch dữ liệu BankChurners.csv — dùng chung cho dashboard, slide và báo cáo.

Các bước xử lý (mỗi bước đều trả lời được khi bị hỏi vấn đáp):
1. Xóa 2 cột Naive_Bayes_Classifier_*: đó là KẾT QUẢ dự đoán của một mô hình có sẵn,
   chứa thông tin của chính cột Attrition_Flag -> giữ lại là "rò rỉ dữ liệu".
2. Bỏ CLIENTNUM khỏi phân tích (chỉ là mã định danh, giữ để tra cứu).
3. Tạo cột Churn = 1 nếu Attrition_Flag == "Attrited Customer", ngược lại 0.
4. Giữ nguyên giá trị "Unknown" như một nhóm riêng (không xóa dòng) vì chiếm tỷ lệ lớn
   (Education ~15%, Income ~11%) — xóa đi sẽ làm lệch mẫu.
5. Tạo nhóm (bin) cho các biến liên tục để vẽ tỷ lệ rời bỏ theo nhóm.
"""
from pathlib import Path

import pandas as pd

DATA_PATH = Path(__file__).resolve().parent / "data" / "BankChurners.csv"

INCOME_ORDER = ["Less than $40K", "$40K - $60K", "$60K - $80K", "$80K - $120K", "$120K +", "Unknown"]
EDU_ORDER = ["Uneducated", "High School", "College", "Graduate", "Post-Graduate", "Doctorate", "Unknown"]
CARD_ORDER = ["Blue", "Silver", "Gold", "Platinum"]
TRANS_CT_BINS = [0, 40, 60, 80, 100, 200]
TRANS_CT_LABELS = ["<40", "40–59", "60–79", "80–99", "≥100"]

INCOME_VI = {
    "Less than $40K": "< $40K", "$40K - $60K": "$40–60K", "$60K - $80K": "$60–80K",
    "$80K - $120K": "$80–120K", "$120K +": "≥ $120K", "Unknown": "Không rõ",
}


def load_data(path: Path = DATA_PATH) -> pd.DataFrame:
    df = pd.read_csv(path)
    nb_cols = [c for c in df.columns if c.startswith("Naive_Bayes")]
    df = df.drop(columns=nb_cols)

    df["Churn"] = (df["Attrition_Flag"] == "Attrited Customer").astype(int)
    df["Trang_thai"] = df["Churn"].map({1: "Rời bỏ", 0: "Ở lại"})
    df["Gioi_tinh"] = df["Gender"].map({"M": "Nam", "F": "Nữ"})

    df["Income_Category"] = pd.Categorical(df["Income_Category"], INCOME_ORDER, ordered=True)
    df["Education_Level"] = pd.Categorical(df["Education_Level"], EDU_ORDER, ordered=True)
    df["Card_Category"] = pd.Categorical(df["Card_Category"], CARD_ORDER, ordered=True)

    df["Nhom_tuoi"] = pd.cut(df["Customer_Age"], [0, 35, 45, 55, 100],
                             labels=["<35", "35–44", "45–54", "≥55"], right=False)
    df["Nhom_so_GD"] = pd.cut(df["Total_Trans_Ct"], TRANS_CT_BINS,
                              labels=TRANS_CT_LABELS, right=False)
    df["Co_du_no"] = df["Total_Revolving_Bal"].gt(0).map({True: "Có dư nợ quay vòng",
                                                          False: "Dư nợ = 0"})
    return df


def churn_rate(s: pd.Series) -> float:
    """Tỷ lệ rời bỏ (%) của một nhóm."""
    return round(100 * s.mean(), 1) if len(s) else float("nan")


def risk_score(df: pd.DataFrame) -> pd.Series:
    """Điểm cảnh báo rời bỏ (0–4) dựa trên 4 quy tắc rút ra từ phân tích — không phải mô hình ML.

    +1 nếu Total_Trans_Ct < 60 (giao dịch ít)
    +1 nếu Total_Revolving_Bal == 0 (không dùng hạn mức trả góp/quay vòng)
    +1 nếu Contacts_Count_12_mon >= 4 (liên hệ ngân hàng nhiều — dấu hiệu bất mãn)
    +1 nếu Total_Ct_Chng_Q4_Q1 < 0.6 (số giao dịch Q4 giảm mạnh so với Q1)
    """
    return (
        (df["Total_Trans_Ct"] < 60).astype(int)
        + (df["Total_Revolving_Bal"] == 0).astype(int)
        + (df["Contacts_Count_12_mon"] >= 4).astype(int)
        + (df["Total_Ct_Chng_Q4_Q1"] < 0.6).astype(int)
    )
