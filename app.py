
from pathlib import Path

import pandas as pd
import streamlit as st

# =========================
# 1. CAU HINH UNG DUNG
# =========================

st.set_page_config(
    page_title="Phân tích doanh thu",
    page_icon="📊",
    layout="wide"
)

st.title("ỨNG DỤNG PHÂN TÍCH DOANH THU")
st.write("Theo dõi doanh thu theo vùng và nhóm hàng.")

# =========================
# 2. DUONG DAN DU LIEU
# =========================

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

ORDERS_PATH = DATA_DIR / "ecommerce_orders_clean.csv"
CUSTOMERS_PATH = DATA_DIR / "customers.csv"

# =========================
# 3. DOC VA GHEP DU LIEU
# =========================


@st.cache_data
def load_data(orders_path, customers_path):

    orders = pd.read_csv(orders_path)
    customers = pd.read_csv(customers_path)

    # Kiem tra cac cot can thiet
    required_orders = [
        "ma_don", "ma_kh", "ngay_dat",
        "nhom_hang", "so_luong", "don_gia"
    ]

    required_customers = ["ma_kh", "vung"]

    for col in required_orders:
        if col not in orders.columns:
            raise ValueError(f"Thiếu cột {col} trong dữ liệu đơn hàng.")

    for col in required_customers:
        if col not in customers.columns:
            raise ValueError(f"Thiếu cột {col} trong dữ liệu khách hàng.")

    # Chuyen doi kieu du lieu
    orders["ngay_dat"] = pd.to_datetime(
        orders["ngay_dat"],
        errors="coerce"
    )

    orders["so_luong"] = pd.to_numeric(
        orders["so_luong"], errors="coerce"
    )

    orders["don_gia"] = pd.to_numeric(
        orders["don_gia"], errors="coerce"
    )

    # Tinh doanh thu neu chua co cot doanh_thu
    if "doanh_thu" not in orders.columns:
        orders["doanh_thu"] = (
            orders["so_luong"] * orders["don_gia"]
        )

    # Ghep du lieu khach hang
    df = orders.merge(
        customers[["ma_kh", "vung"]],
        on="ma_kh",
        how="left",
        validate="many_to_one"
    )

    df = df.dropna(
        subset=[
            "ngay_dat", "nhom_hang",
            "vung", "doanh_thu"
        ]
    )

    return df

if not ORDERS_PATH.exists() or not CUSTOMERS_PATH.exists():
    st.error("Không tìm thấy file dữ liệu trong thư mục data.")
    st.stop()

try:
    df = load_data(str(ORDERS_PATH), str(CUSTOMERS_PATH))
except Exception as e:
    st.error(f"Lỗi khi đọc hoặc ghép dữ liệu: {e}")
    st.stop()

# =========================
# 4. BO LOC DU LIEU
# =========================

st.sidebar.header("BỘ LỌC")

regions = sorted(df["vung"].dropna().unique())
categories = sorted(df["nhom_hang"].dropna().unique())

selected_region = st.sidebar.selectbox(
    "Chọn vùng",
    ["Tất cả"] + regions
)

selected_category = st.sidebar.selectbox(
    "Chọn nhóm hàng",
    ["Tất cả"] + categories
)

filtered_df = df.copy()

if selected_region != "Tất cả":
    filtered_df = filtered_df[
        filtered_df["vung"] == selected_region
    ]

if selected_category != "Tất cả":
    filtered_df = filtered_df[
        filtered_df["nhom_hang"] == selected_category
    ]

# =========================
# 5. HIEN THI KPI
# =========================

st.subheader("1. CÁC CHỈ SỐ KPI")

total_revenue = filtered_df["doanh_thu"].sum()
total_orders = filtered_df["ma_don"].nunique()
average_order_value = (
    total_revenue / total_orders
    if total_orders > 0 else 0
)
total_quantity = filtered_df["so_luong"].sum()

col1, col2, col3, col4 = st.columns(4)

col1.metric("Tổng doanh thu", f"{total_revenue:,.0f} đ")
col2.metric("Tổng số đơn hàng", f"{total_orders:,.0f}")
col3.metric("Giá trị đơn hàng trung bình", f"{average_order_value:,.0f} đ")
col4.metric("Tổng số lượng bán", f"{total_quantity:,.0f}")

# =========================
# 6. DOANH THU THEO THANG
# =========================

st.subheader("2. BIỂU ĐỒ DOANH THU THEO THÁNG")

if filtered_df.empty:
    st.warning("Không có dữ liệu phù hợp với bộ lọc.")
else:
    monthly_df = (
        filtered_df
        .set_index("ngay_dat")
        .resample("MS")["doanh_thu"]
        .sum()
        .reset_index()
    )

    monthly_df["Tháng"] = (
        monthly_df["ngay_dat"].dt.strftime("%m/%Y")
    )

    monthly_df = monthly_df.rename(
        columns={"doanh_thu": "Doanh thu"}
    )

    st.bar_chart(
        monthly_df.set_index("Tháng")["Doanh thu"]
    )

    st.subheader("3. BẢNG DOANH THU THEO THÁNG")

    st.dataframe(
        monthly_df[["Tháng", "Doanh thu"]],
        use_container_width=True,
        hide_index=True
    )

st.caption(
    "Nguồn dữ liệu: ecommerce_orders_clean.csv và customers.csv"
)
