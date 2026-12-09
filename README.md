# Dashboard phân tích rời bỏ thẻ tín dụng — Đề tài 4

## Chạy nhanh (Windows)
Bấm đúp **ChayDashboard.bat**. Lần đầu sẽ tự cài thư viện, sau đó trình duyệt mở `http://localhost:8501`.

## Chạy bằng lệnh
```
pip install -r requirements.txt
streamlit run app.py
```
Cần Python 3.10 trở lên.

## Cấu trúc
| File | Vai trò |
|---|---|
| `data/BankChurners.csv` | Dữ liệu gốc (Kaggle: sakshigoyal7/credit-card-customers) |
| `data_prep.py` | Làm sạch dữ liệu, tạo cột Churn, nhóm biến, hàm điểm cảnh báo |
| `app.py` | Dashboard Streamlit 2 tab |
| `make_charts.py` | Xuất biểu đồ PNG + `charts/stats.json` cho slide và báo cáo |
| `.streamlit/config.toml` | Màu giao diện |

## Logic tính toán chính
- **Churn** = 1 nếu `Attrition_Flag == "Attrited Customer"`.
- **Tỷ lệ rời bỏ** của một nhóm = số khách rời bỏ / số khách trong nhóm × 100.
- **Điểm cảnh báo (0–4)**: +1 cho mỗi điều kiện: `Total_Trans_Ct < 60`, `Total_Revolving_Bal == 0`,
  `Contacts_Count_12_mon >= 4`, `Total_Ct_Chng_Q4_Q1 < 0.6`. Đây là quy tắc rút ra từ phân tích, không phải mô hình máy học.
- Đã **xóa 2 cột Naive_Bayes_Classifier_*** vì là kết quả dự đoán có sẵn (rò rỉ nhãn).
