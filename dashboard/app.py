import os
import time
from datetime import datetime

import pandas as pd
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8000")

st.set_page_config(page_title="Farm IoT Dashboard", layout="wide")
st.title("Farm IoT Dashboard")


@st.cache_data(ttl=10)
def fetch_sensors():
    r = requests.get(f"{BACKEND_URL}/sensors", timeout=10)
    r.raise_for_status()
    return r.json()


def fetch_data(site: str, sensor_type: str, limit: int = 500):
    params = {"site": site, "sensor_type": sensor_type, "limit": limit}
    r = requests.get(f"{BACKEND_URL}/data", params=params, timeout=20)
    r.raise_for_status()
    return r.json()


def analyze(site: str, question: str, sensor_type: str | None, hours: int):
    body = {"site": site, "question": question, "sensor_type": sensor_type, "hours": hours}
    r = requests.post(f"{BACKEND_URL}/analyze", json=body, timeout=120)
    r.raise_for_status()
    return r.json()


with st.sidebar:
    st.header("Controls")
    sensors = fetch_sensors()
    sites = sorted({s["site"] for s in sensors}) if sensors else []
    site = st.selectbox("Site", options=sites, index=0 if sites else None)
    sensor_types = sorted({s["sensor_type"] for s in sensors if s["site"] == site}) if site else []
    sensor_type = st.selectbox("Sensor Type", options=sensor_types, index=0 if sensor_types else None)
    limit = st.slider("Max Points", min_value=100, max_value=5000, value=500, step=100)
    hours = st.slider("Analysis Window (hours)", min_value=1, max_value=168, value=24)
    question = st.text_area("Ask the LLM", value="Any irrigation or ventilation advice today?", height=100)
    run_analysis = st.button("Analyze", type="primary")

col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Sensor Readings")
    if site and sensor_type:
        try:
            data = fetch_data(site, sensor_type, limit)
            if data:
                df = pd.DataFrame(data)
                df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
                df = df.sort_values("timestamp")
                st.line_chart(df.set_index("timestamp")["value"], height=360)
                st.dataframe(df.tail(50), use_container_width=True)
            else:
                st.info("No data yet for selection.")
        except Exception as e:
            st.error(f"Failed to load data: {e}")
    else:
        st.info("Select a site and sensor type to view data.")

with col2:
    st.subheader("LLM Insights")
    if run_analysis and site and question:
        with st.spinner("Asking LLM..."):
            try:
                res = analyze(site, question, sensor_type if sensor_type else None, hours)
                st.markdown("**Summary**")
                st.json(res.get("summary", {}))
                st.markdown("**Answer**")
                st.write(res.get("answer", ""))
            except Exception as e:
                st.error(f"Analysis failed: {e}")

