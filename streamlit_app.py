import joblib
import numpy as np
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from streamlit_autorefresh import st_autorefresh

# ------------------ LOAD ML MODEL ------------------



st.set_page_config(page_title="Smart Energy Monitoring Dashboard", layout="wide")
st.title("⚡ Smart Energy Monitoring Dashboard")

st.sidebar.header("🔌 Data Mode")
data_mode = st.sidebar.radio(
    "Select data source",
    ["📂 Offline CSV", "📡 Live MQTT"]
)

if data_mode == "📡 Live MQTT":
    st_autorefresh(interval=2000, key="refresh")

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
LIVE_FILE = DATA_DIR / "live_energy_data.csv"
DEFAULT_DATASET = DATA_DIR / "synthetic_energy_data.csv"

MODEL_DIR = BASE_DIR / "models"
lightgbm_model = joblib.load(MODEL_DIR / "lightgbm_power.pkl")

def load_csv(path):
    df = pd.read_csv(path)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df.set_index("timestamp")

def prepare_features(df):
    df_feat = df.copy()

    df_feat["day_of_week"] = df_feat.index.dayofweek
    df_feat["hour"] = df_feat.index.hour
    df_feat["minute"] = df_feat.index.minute

    df_feat = df_feat.rename(columns={
        "current": "current_A",
        "voltage": "voltage_V"
    })

    FEATURES = [
        "current_A",
        "voltage_V",
        "power_W",
        "energy_kWh",
        "day_of_week",
        "hour",
        "minute"
    ]

    return df_feat[FEATURES]


if data_mode == "📡 Live MQTT":
    if not LIVE_FILE.exists():
        st.info("Waiting for live data...")
        st.stop()
    df = load_csv(LIVE_FILE)
else:
    st.sidebar.header("📂 Data Source")
    uploaded = st.sidebar.file_uploader("Upload CSV", type=["csv"])
    if uploaded is not None:
        df = load_csv(uploaded)
    elif DEFAULT_DATASET.exists():
        df = load_csv(DEFAULT_DATASET)
    else:
        st.error("No dataset available")
        st.stop()

# ------------------ DASHBOARD ------------------

st.subheader("📊 Recent Data")
st.dataframe(df.tail(20))

st.header("💰 Cost Summary")
tariff = st.sidebar.number_input("Tariff (Rs/kWh)", 1.0, 20.0, 8.0)

df["cost_Rs"] = df["energy_kWh"] * tariff

c1, c2, c3 = st.columns(3)
c1.metric("Total Energy (kWh)", f"{df.energy_kWh.sum():.3f}")
c2.metric("Total Cost (Rs)", f"{df.cost_Rs.sum():.2f}")
c3.metric("Avg Daily Cost (Rs)", f"{df.cost_Rs.resample('D').sum().mean():.2f}")

st.header("📈 Power Usage")
fig, ax = plt.subplots(figsize=(12,4))
ax.plot(df.index, df.power_W)
ax.set_ylabel("Power (W)")
st.pyplot(fig)

st.header("🚨 Peak Detection")
threshold = df.power_W.mean() + 2 * df.power_W.std()
df["peak"] = df.power_W > threshold
st.write("Peak events:", df.peak.sum())


# ------------------ POWER FORECAST ------------------

st.header("🔮 Power Forecast (Next 1 Hour)")

if len(df) >= 10:
    X_pred = prepare_features(df.tail(10))
    y_forecast = lightgbm_model.predict(X_pred)

    forecast_index = pd.date_range(
        start=df.index[-1],
        periods=len(y_forecast),
        freq="15min"
    )

    forecast_series = pd.Series(y_forecast, index=forecast_index)

    fig_f, ax_f = plt.subplots(figsize=(12, 4))
    ax_f.plot(df.index[-50:], df["power_W"].tail(50), label="Actual")
    ax_f.plot(
        forecast_series.index,
        forecast_series.values,
        linestyle="--",
        label="Forecast (LightGBM)"
    )
    ax_f.set_ylabel("Power (W)")
    ax_f.set_xlabel("Time")
    ax_f.legend()
    ax_f.grid(True)

    st.pyplot(fig_f)
else:
    st.info("Not enough data yet for prediction.")


