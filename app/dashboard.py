"""
dashboard.py

Agri Market Price Analyzer — Streamlit dashboard.

Uses the per-series model-selection strategy from your Week 3 analysis:
- For commodity/market pairs where XGBoost beat the naive baseline,
  load the saved model from models/ and predict.
- For pairs where naive won, just use Lag_7 (last week's price) directly
  — no model needed, and it's the more accurate choice for that series.

Run with:
    streamlit run app/dashboard.py

Expects (relative to wherever you run this from):
    data/processed/merged.csv
    models/<Commodity>_<Market>.pkl   (only for pairs where XGBoost won)
    A results table (results_df) describing which method won per pair —
    recreated here as BEST_METHOD below. Update this dict to match your
    actual results_df output from the notebook.
"""

import os
import joblib
import pandas as pd
import streamlit as st
import plotly.express as px

st.set_page_config(page_title="Agri Market Price Analyzer", layout="wide")

MERGED_FILE = "data/processed/merged.csv"
MODELS_DIR = "models"

FEATURES = [
    "Lag_1", "Lag_7", "Lag_14", "Lag_30", "Rolling_Mean_7", "Rolling_Std_7",
    "Rolling_Mean_30", "Rolling_Std_30", "Day_of_Week", "Month",
    "temp_max", "temp_min", "rainfall_mm", "rainfall_roll_sum_7",
]

# Paste your actual results_df["Best_Method"] findings here.
# Format: (Commodity, Market): "XGBoost" or "Naive"
BEST_METHOD = {
    ("Onion", "Bishnupur (Bankura)"): "XGBoost",
    ("Onion", "Champadanga"): "XGBoost",
    ("Onion", "Gulavati"): "Naive",
    ("Onion", "Kalipur"): "XGBoost",
    ("Onion", "Puwaha"): "XGBoost",
    ("Onion", "Sambhal"): "XGBoost",
    ("Potato", "Bishnupur (Bankura)"): "XGBoost",
    ("Potato", "Champadanga"): "XGBoost",
    ("Potato", "Gulavati"): "Naive",
    ("Potato", "Kalipur"): "XGBoost",
    ("Potato", "Khatra"): "XGBoost",
    ("Potato", "Puwaha"): "XGBoost",
    ("Potato", "Sambhal"): "Naive",
    ("Rice", "Bishnupur (Bankura)"): "Naive",
    ("Rice", "Champadanga"): "Naive",
    ("Rice", "Kalipur"): "Naive",
    ("Rice", "Khatra"): "Naive",
}


def safe_model_name(commodity: str, market: str) -> str:
    return f"{commodity}_{market}".replace(" ", "_").replace("(", "").replace(")", "")


@st.cache_data
def load_data():
    if not os.path.exists(MERGED_FILE):
        return None
    return pd.read_csv(MERGED_FILE, parse_dates=["Arrival_Date"])


@st.cache_resource
def load_model(commodity: str, market: str):
    path = os.path.join(MODELS_DIR, f"{safe_model_name(commodity, market)}.pkl")
    if os.path.exists(path):
        return joblib.load(path)
    return None


df = load_data()

st.title("🌾 Agricultural Market Price Analyzer")

if df is None:
    st.warning(
        f"No data found at `{MERGED_FILE}`. Run the ingestion/merge pipeline "
        f"first, then run this app from the project root folder."
    )
    st.stop()

# --- Sidebar filters ---------------------------------------------------

st.sidebar.header("Filters")
commodity = st.sidebar.selectbox("Commodity", sorted(df["Commodity"].unique()))
markets_for_commodity = sorted(df[df["Commodity"] == commodity]["Market"].unique())
market = st.sidebar.selectbox("Market", markets_for_commodity)

filtered = df[(df["Commodity"] == commodity) & (df["Market"] == market)].sort_values("Arrival_Date")

tab1, tab2, tab3 = st.tabs(["📈 Price Trends", "🔮 Forecast", "🌦️ Weather Correlation"])

with tab1:
    st.subheader(f"{commodity} price trend — {market}")
    if filtered.empty:
        st.info("No data for this commodity/market combination.")
    else:
        fig = px.line(
            filtered, x="Arrival_Date", y="Modal_Price",
            labels={"Arrival_Date": "Date", "Modal_Price": "Modal Price (Rs./Quintal)"},
        )
        st.plotly_chart(fig, use_container_width=True)

        col1, col2, col3 = st.columns(3)
        col1.metric("Latest price", f"₹{filtered['Modal_Price'].iloc[-1]:,.0f}")
        col2.metric("30-day avg", f"₹{filtered['Modal_Price'].tail(30).mean():,.0f}")
        if len(filtered) >= 30:
            change = (filtered["Modal_Price"].iloc[-1] / filtered["Modal_Price"].iloc[-30] - 1) * 100
            col3.metric("30-day change", f"{change:.1f}%")

with tab2:
    st.subheader(f"Forecast — {commodity}, {market}")

    best_method = BEST_METHOD.get((commodity, market), "Naive")
    st.caption(
        f"Model selected for this series: **{best_method}** "
        f"(chosen based on Week 3 MAPE comparison)"
    )

    if filtered.empty:
        st.info("No data for this commodity/market combination.")
    else:
        latest_row = filtered.iloc[-1]

        if best_method == "XGBoost":
            model = load_model(commodity, market)

            if model is not None:
                X_latest = latest_row[FEATURES].to_frame().T.copy()

                # Convert features to numeric
                for col in FEATURES:
                    X_latest[col] = pd.to_numeric(
                        X_latest[col], errors="coerce"
                    )

                # Handle missing values
                X_latest = X_latest.fillna(0)

                prediction = model.predict(X_latest)[0]

                st.metric(
                    "Predicted next price (XGBoost)",
                    f"₹{prediction:,.0f}"
                )

            else:
                st.warning(
                    f"No saved model found for {commodity}/{market}. "
                    f"Run the model-training step from your notebook and save it to "
                    f"`models/{safe_model_name(commodity, market)}.pkl`."
                )

        else:
            # Naive: last week's price is the forecast
            prediction = latest_row["Lag_7"]

            st.metric(
                "Predicted next price (naive, last week's price)",
                f"₹{prediction:,.0f}"
            )

            st.caption(
                "This series is stable enough that a simple baseline "
                "outperforms XGBoost — see Week 3 analysis."
            )
with tab3:
    st.subheader(f"Rainfall / temperature vs price — {commodity}, {market}")
    if filtered.empty:
        st.info("No data for this selection.")
    else:
        fig2 = px.scatter(
            filtered, x="temp_max", y="Modal_Price", color="Month",
            labels={"temp_max": "Max Temperature (°C)", "Modal_Price": "Modal Price (Rs./Quintal)"},
        )
        st.plotly_chart(fig2, use_container_width=True)

        corr_cols = ["Modal_Price", "temp_max", "temp_min", "rainfall_mm", "rainfall_roll_sum_7"]
        st.write("Correlation matrix:")
        st.dataframe(filtered[corr_cols].corr())
