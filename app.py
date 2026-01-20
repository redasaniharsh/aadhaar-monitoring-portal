import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from prophet import Prophet
from sklearn.ensemble import IsolationForest
import numpy as np
import hashlib
import time
import random
import glob
import os
import streamlit.components.v1 as components

# --- Page Config ---
st.set_page_config(
    page_title="UIDAI Analytics Portal", 
    layout="wide", 
    page_icon="🇮🇳",
    initial_sidebar_state="expanded"
)

# --- Security / Session State Setup ---
if 'auth_stage' not in st.session_state:
    st.session_state.auth_stage = 'login' # login -> otp -> biometric -> dashboard
if 'user_role' not in st.session_state:
    st.session_state.user_role = None
    
# OTP States
if 'otp_secret' not in st.session_state:
    st.session_state.otp_secret = None
if 'otp_expiry' not in st.session_state:
    st.session_state.otp_expiry = 0
if 'otp_attempts' not in st.session_state:
    st.session_state.otp_attempts = 0
if 'otp_generated' not in st.session_state:
    st.session_state.otp_generated = False 

# --- Model Result Persistence ---
if 'last_forecast_days' not in st.session_state:
    st.session_state.last_forecast_days = None
if 'forecast_end_date' not in st.session_state:
    st.session_state.forecast_end_date = None
if 'forecast_uncertainty' not in st.session_state:
    st.session_state.forecast_uncertainty = None
if 'last_contamination' not in st.session_state:
    st.session_state.last_contamination = None
if 'anomalies_count' not in st.session_state:
    st.session_state.anomalies_count = None
if 'anomalies_df' not in st.session_state:
    st.session_state.anomalies_df = None
if 'anomalies_context' not in st.session_state:
    st.session_state.anomalies_context = None
if 'forecast_summary' not in st.session_state:
    st.session_state.forecast_summary = None


# --- Mock User Database (Hashed Passwords) ---
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# Demo Users Only
USERS = {
    "admin": {"hash": hash_password("admin123"), "role": "Administrative Officer"},
    "analyst": {"hash": hash_password("analyst123"), "role": "Data Analyst"},
    "viewer": {"hash": hash_password("viewer123"), "role": "Viewer"}
}

# --- Custom CSS for UIDAI / Govt Look ---
st.markdown("""
    <style>
    /* Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Segoe+UI:wght@400;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Segoe UI', 'Roboto', sans-serif;
        color: #333;
    }
    
    /* Backgrounds */
    .main { background-color: #f8f9fa; }
    .stApp { background-color: #f8f9fa; margin-top: 50px; } /* Margin for fixed header */
    
    /* Sticky Dashboard Header */
    .dashboard-header {
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 70px;
        background-color: white;
        z-index: 99999;
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0 25px;
        box-shadow: 0 2px 5px rgba(0,0,0,0.1);
        border-bottom: 3px solid #f36f21; /* Saffron Accent */
    }
    
    .header-title-box {
        display: flex;
        align-items: center;
        gap: 15px;
    }
    
    .header-text h1 {
        font-size: 1.2rem;
        margin: 0;
        color: #0c2d48; /* UIDAI Blue */
        font-weight: 700;
    }

    .header-text p {
        font-size: 0.8rem;
        margin: 0;
        color: #666;
    }
    
    .header-badges {
        display: flex;
        align-items: center;
        gap: 15px;
    }

    .real-data-badge {
        background-color: #e8f5e9;
        color: #2e7d32; /* Success Green */
        padding: 5px 12px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
        border: 1px solid #c8e6c9;
    }

    /* Sidebar Styling */
    section[data-testid="stSidebar"] {
        background-color: #0c2d48; /* Dark Blue Sidebar */
        color: white;
    }
    
    section[data-testid="stSidebar"] .block-container {
        padding-top: 2rem;
    }
    
    div[data-testid="stSidebarUserContent"] label {
        color: #e0e0e0 !important;
        font-weight: 500;
    }
    
    /* Card-like styling for Sidebar Widgets NOT possible directly in CSS for specific widgets easily, 
       but we can style the container */

    /* Premium KPI Cards */
    div[data-testid="stMetric"] {
        background-color: white;
        padding: 20px;
        border-radius: 12px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.05);
        border: 1px solid #eee;
        transition: transform 0.2s, box-shadow 0.2s;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        border-color: #f36f21; /* Saffron hover border */
    }
    
    div[data-testid="stMetricLabel"] { 
        font-size: 0.95rem; 
        color: #555; 
        font-weight: 500;
    }
    div[data-testid="stMetricValue"] { 
        font-size: 1.8rem; 
        color: #0c2d48; 
        font-weight: 700; 
    }
    
    /* Login Styles */
    .login-container {
        display: flex;
        justify-content: center;
        align-items: center;
        padding-top: 30px;
    }
    .login-wrapper {
        background: white;
        padding: 2rem;
        border-radius: 15px;
        box-shadow: 0 10px 25px rgba(0,0,0,0.1);
        border-top: 6px solid #f36f21;
        width: 100%;
        max-width: 480px;
        text-align: center;
    }
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
        margin-bottom: 20px;
        border-bottom: 2px solid #e0e0e0;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: transparent;
        border-radius: 8px 8px 0 0;
        padding: 8px 16px;
        font-weight: 600;
        color: #666;
        border: none;
    }
    .stTabs [aria-selected="true"] {
        background-color: white;
        border-bottom: 3px solid #0c2d48; /* Active tab blue underline */
        color: #0c2d48;
    }
    
    /* Footer */
    .footer {
        position: fixed;
        left: 0;
        bottom: 0;
        width: 100%;
        background-color: #0c2d48;
        color: white;
        text-align: center;
        padding: 8px;
        font-size: 12px;
        z-index: 10000;
        letter-spacing: 0.5px;
    }
    
    /* Primary Buttons */
    .stButton > button {
        background-color: #0c2d48;
        color: white;
        border-radius: 6px;
        font-weight: 600;
        border: none;
    }
    .stButton > button:hover {
        background-color: #0a2339;
        color: white;
    }

    </style>
""", unsafe_allow_html=True)

# --- Helper Functions ---
def logout():
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.rerun()

# ==========================================
# AUTHENTICATION STAGES
# ==========================================

def render_login():
    # Centered Layout
    col1, col2, col3 = st.columns([1, 1.5, 1])
    
    with col2:
        st.markdown('<div class="login-container">', unsafe_allow_html=True)
        st.markdown('<div class="login-wrapper">', unsafe_allow_html=True)
        
        # Logo Area
        try:
            st.image("assets/aadhaar_banner.png", width=380)
        except:
             st.markdown("<h2>🇮🇳 UIDAI</h2>", unsafe_allow_html=True)
        
        st.markdown("""
            <h3 style="color: #0c2d48; margin-bottom: 5px;">Unified Analytics Portal</h3>
            <p style="font-size: 13px; color: #777;">Secure Government Gateway</p>
            <hr style="margin: 20px 0; border: 0; border-top: 1px solid #eee;">
        """, unsafe_allow_html=True)
        
        with st.form("login_form"):
            username = st.text_input("Username", placeholder="e.g. admin")
            password = st.text_input("Password", type="password", placeholder="••••••••")
            submitted = st.form_submit_button("🔒 Secure Login", width='stretch', type="primary")
            
            if submitted:
                # Demo login check
                if username in USERS and USERS[username]["hash"] == hash_password(password):
                    st.session_state.user_role = USERS[username]["role"]
                    st.session_state.auth_stage = 'otp'
                    # Reset OTP state completely on fresh login
                    st.session_state.otp_attempts = 0
                    st.session_state.otp_generated = False
                    st.session_state.otp_secret = None
                    st.session_state.otp_expiry = 0
                    st.rerun()
                else:
                    st.error("❌ Access Denied: Invalid Credentials")
        
        st.markdown("""
            <div style="margin-top: 25px; font-size: 11px; color: #999; background: #f8f9fa; padding: 10px; border-radius: 5px;">
                CONFIDENTIAL: Unauthorized access to UIDAI Central Identity Data Repository (CIDR) analytics is a punishable offense under the Aadhaar Act, 2016.
            </div>
        """, unsafe_allow_html=True)
        
        st.markdown('</div></div>', unsafe_allow_html=True) 

def render_otp():
    # Reuse similar centered layout
    col1, col2, col3 = st.columns([1, 1.5, 1])
    with col2:
        st.markdown('<div class="login-container">', unsafe_allow_html=True)
        st.markdown('<div class="login-wrapper">', unsafe_allow_html=True)
        
        try:
            st.image("assets/aadhaar_banner.png", width=300)
        except:
            pass
            
        st.markdown("### 🔐 Multi-Factor Auth")
        st.info("Enter the Verification Code (OTP) sent to your registered secure device.")
        
        is_expired = False
        if st.session_state.otp_generated:
            remaining_time = int(st.session_state.otp_expiry - time.time())
            if remaining_time <= 0:
                is_expired = True
                st.error("⚠️ OTP Expired. Please resend.")
            else:
                st.caption(f"⏱️ Link expires in {remaining_time}s")

        b1, b2 = st.columns(2)
        
        if not st.session_state.otp_generated or is_expired:
            if b1.button("📩 Send OTP", type="primary", width='stretch'):
                st.session_state.otp_secret = str(random.randint(100000, 999999))
                st.session_state.otp_expiry = time.time() + 120 
                st.session_state.otp_generated = True
                st.session_state.otp_attempts = 0
                st.rerun()
        else:
            if b2.button("🔄 Resend", width='stretch'):
                st.session_state.otp_secret = str(random.randint(100000, 999999))
                st.session_state.otp_expiry = time.time() + 120
                st.session_state.otp_generated = True
                st.session_state.otp_attempts = 0
                st.toast("OTP Resent Successfully!")
                st.rerun()

        if st.session_state.otp_generated and not is_expired:
            st.success("✅ OTP Sent to +91-XXXXX-XX832")
            
            with st.expander("🛠️ Demo: View OTP", expanded=True):
                st.markdown(f"**Code**: `{st.session_state.otp_secret}`")
            
            # OTP Input
            otp_input = st.text_input("Enter 6-digit Code", max_chars=6, key="otp_input_field")
            
            if st.button("Verify & Proceed", width='stretch', type="primary"):
                if otp_input == st.session_state.otp_secret:
                    st.success("Identity Verified!")
                    time.sleep(0.5)
                    st.session_state.otp_secret = None
                    st.session_state.otp_generated = False
                    st.session_state.otp_expiry = 0
                    st.session_state.auth_stage = 'biometric'
                    st.rerun()
                else:
                    st.session_state.otp_attempts += 1
                    attempts_left = 3 - st.session_state.otp_attempts
                    if attempts_left <= 0:
                        st.error("❌ Session Locked due to multiple failures.")
                        time.sleep(2)
                        logout()
                    else:
                        st.error(f"❌ Incorrect Code. Attempts left: {attempts_left}")
        
        st.markdown('</div></div>', unsafe_allow_html=True) 

def render_biometric():
    col1, col2, col3 = st.columns([1, 1.5, 1])
    with col2:
        st.markdown('<div class="login-container">', unsafe_allow_html=True)
        st.markdown('<div class="login-wrapper">', unsafe_allow_html=True)
        
        st.image("assets/aadhaar_banner.png", width=300)
        st.markdown("### ☝️ Biometric Validation")
        st.warning("Place your registered finger on the scanner to proceed.")
        
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🔴 Activate Scanner", width='stretch', type="primary"):
            with st.spinner("Acquiring Biometrics..."):
                time.sleep(1.2)
            with st.spinner("Validating against CIDR..."):
                time.sleep(1.2)
            st.success("Authentication Successful!")
            time.sleep(1)
            st.session_state.auth_stage = 'dashboard'
            st.rerun()
            
        st.markdown('</div></div>', unsafe_allow_html=True) 

# ==========================================
# DASHBOARD LOGIC
# ==========================================

@st.cache_data(show_spinner="Loading Aadhaar Datasets...")
def load_data():
    """
    Robust data loader matching previous logic.
    """
    categories = {
        'Biometric': 'api_data_aadhar_biometric_*.csv',
        'Demographic': 'api_data_aadhar_demographic_*.csv',
        'Enrolment': 'api_data_aadhar_enrolment_*.csv'
    }
    
    master_frames = []
    
    for category_name, file_pattern in categories.items():
        files = glob.glob(file_pattern)
        if not files: continue
        for file in files:
            try:
                df = pd.read_csv(file)
                df.columns = df.columns.str.lower().str.strip()
                state_col = next((c for c in ['state', 'state_name', 'statename'] if c in df.columns), None)
                if state_col: df.rename(columns={state_col: 'state'}, inplace=True)
                else: df['state'] = "Unknown State"
                
                district_col = next((c for c in ['district', 'district_name', 'dist_name', 'dist'] if c in df.columns), None)
                if district_col: df.rename(columns={district_col: 'district'}, inplace=True)
                else: df['district'] = "All Districts"
                
                if 'date' in df.columns:
                    df['date'] = pd.to_datetime(df['date'], dayfirst=True, errors='coerce')
                else: continue

                df = df.dropna(subset=['date'])

                non_metric_cols = ['date', 'state', 'district', 'pincode', 'pin_code', 'zip', 'category']
                numeric_candidates = df.select_dtypes(include=[np.number]).columns.tolist()
                metric_cols = [c for c in numeric_candidates if c not in non_metric_cols]
                
                if not metric_cols: continue
                
                df['category'] = category_name
                melted = df.melt(id_vars=['date', 'state', 'district', 'category'], value_vars=metric_cols, var_name='metric_name', value_name='value')
                melted['value'] = melted['value'].fillna(0)
                master_frames.append(melted)
                
            except Exception as e:
                print(f"Error loading {file}: {e}")
                continue

    if not master_frames:
        st.error("No data files could be loaded.")
        return None
        
    master_df = pd.concat(master_frames, ignore_index=True)
    master_df['value'] = pd.to_numeric(master_df['value'], errors='coerce').fillna(0)
    
    # --- Feature Engineering ---
    master_df['year'] = master_df['date'].dt.year
    master_df['month'] = master_df['date'].dt.month
    master_df['quarter'] = master_df['date'].dt.quarter
    master_df['day_of_week'] = master_df['date'].dt.dayofweek
    master_df['month_name'] = master_df['date'].dt.month_name()
    master_df['weekday_name'] = master_df['date'].dt.day_name()
    
    return master_df

def render_dashboard():
    df = load_data()
    
    if df is None or df.empty:
        st.error("Dataset is empty. Cannot render dashboard.")
        st.stop()
        
    # --- FIXED HEADER ---
    st.markdown(f"""
        <div class="dashboard-header">
            <div class="header-title-box">
                <img src="https://uidai.gov.in/images/logo/aadhaar_english_logo.svg" height="45">
                <div class="header-text">
                    <h1>UIDAI Aadhaar Data Insights Dashboard</h1>
                    <p>Enrolment & Update Trends | Forecasting | Anomaly Detection</p>
                </div>
            </div>
            <div class="header-badges">
                <span class="real-data-badge">✅ Real Aadhaar Dataset Mode</span>
                <span style="background-color: #f36f21; color: white; padding: 5px 12px; border-radius: 20px; font-size: 0.8rem; font-weight: 600;">
                    👤 {st.session_state.user_role.upper()}
                </span>
            </div>
        </div>
    """, unsafe_allow_html=True)
        
    # --- Sidebar ---
    
    with st.sidebar:
        try:
             st.markdown("<h2 style='color: white; border-bottom: 2px solid #f36f21; padding-bottom: 10px;'>📊 Analysis Filters</h2>", unsafe_allow_html=True)
        except:
            pass
            
        # 1. Category Filter
        categories = ['All'] + sorted(df['category'].unique().tolist())
        selected_category = st.selectbox("📂 Category", categories)
        
        if selected_category != 'All':
            df_cat = df[df['category'] == selected_category]
        else:
            df_cat = df.copy()

        # 2. State Filter
        states = ['All'] + sorted(df_cat['state'].unique().tolist())
        selected_state = st.selectbox("📍 State", states)
        
        if selected_state != 'All':
            df_state = df_cat[df_cat['state'] == selected_state]
        else:
            df_state = df_cat.copy()
            
        # 3. District Filter
        districts = ['All'] + sorted(df_state['district'].unique().tolist())
        selected_district = st.selectbox("🏙️ District", districts)
        
        if selected_district != 'All':
            df_dist = df_state[df_state['district'] == selected_district]
        else:
            df_dist = df_state.copy()
            
        # 4. Metric Filter
        available_metrics = sorted(df_dist['metric_name'].unique().tolist())
        if not available_metrics:
            st.error("No metrics available.")
            st.stop()
            
        selected_metric = st.selectbox("📊 Metric", available_metrics)
        df_metric = df_dist[df_dist['metric_name'] == selected_metric]

        # 5. Date Range
        if df_metric.empty:
            st.warning("No data found.")
            st.stop()
            
        min_d, max_d = df_metric['date'].min().date(), df_metric['date'].max().date()
        
        if min_d == max_d:
            date_range = (min_d, max_d)
            st.info(f"📅 Date: {min_d}")
        else:
            date_range = st.date_input("📅 Date Range", (min_d, max_d), min_value=min_d, max_value=max_d)
            
        if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
            s_date, e_date = date_range
            df_filtered = df_metric[(df_metric['date'].dt.date >= s_date) & (df_metric['date'].dt.date <= e_date)]
        else:
            df_filtered = df_metric

        # Sidebar Stats
        total_records = len(df_filtered)
        st.markdown("---")
        st.markdown(f"<div style='color: white;'><b>📊 Records:</b> {total_records:,}</div>", unsafe_allow_html=True)
        
        # Download
        csv = df_filtered.to_csv(index=False).encode('utf-8')
        st.download_button("📥 Export CSV", csv, "uidai_data_export.csv", "text/csv")
        
        st.markdown("---")
        if st.button("Log Out", type="secondary"):
            logout()

    # --- Main Content (Pushed down by margin in CSS) ---
    
    # Filter Badges (UI Polish)
    with st.container():
        # Use simple date formatting
        dr_str = f"{date_range[0]} - {date_range[1]}" if isinstance(date_range, (list, tuple)) and len(date_range) == 2 else str(date_range)
        
        # We can use columns to create a "badge bar"
        b1, b2, b3, b4, b5 = st.columns(5)
        b1.info(f"📂 {selected_category}")
        b2.info(f"📍 {selected_state}")
        b3.info(f"🏙️ {selected_district}")
        b4.info(f"📊 {selected_metric}")
        b5.info(f"📅 {dr_str}")

    # Tabs
    t1, t2, t3, t4, t5 = st.tabs(["📂 Overview", "📈 Trends", "🔮 Forecasting", "🚨 Anomaly Detection", "ℹ️ About"])
    
    with t1:
        # --- A) DATA QUALITY MODULE ---
        with st.expander("📌 Data Quality Report (Auto-Generated)", expanded=False):
            dq1, dq2, dq3, dq4, dq5 = st.columns(5)
            n_rows = len(df_filtered)
            n_dupe = df_filtered.duplicated().sum()
            n_missing = df_filtered['value'].isnull().sum()
            
            # Date Gaps
            if not df_filtered.empty:
                full_date_range = pd.date_range(start=df_filtered['date'].min(), end=df_filtered['date'].max())
                missing_dates = len(full_date_range) - df_filtered['date'].nunique()
                coverage_str = f"{df_filtered['date'].min().date()} to {df_filtered['date'].max().date()}"
            else:
                missing_dates = 0
                coverage_str = "N/A"
                
            # Outliers (Z-Score > 3)
            if not df_filtered.empty and df_filtered['value'].std() > 0:
                z_scores = (df_filtered['value'] - df_filtered['value'].mean()) / df_filtered['value'].std()
                n_outliers = (z_scores.abs() > 3).sum()
            else:
                n_outliers = 0

            dq1.metric("Total Records", f"{n_rows:,}")
            dq2.metric("Duplicates", f"{n_dupe}")
            dq3.metric("Missing Values", f"{n_missing}")
            dq4.metric("Date Gaps (Days)", f"{missing_dates}")
            dq5.metric("Stat. Outliers", f"{n_outliers}")
            st.caption(f"📅 Data Coverage: {coverage_str}")

        st.markdown("### Executive Summary")
        
        # --- Model Summary Section ---
        if st.session_state.last_forecast_days or st.session_state.anomalies_count is not None:
             with st.expander("🧠 Analytics Insights (AI Models)", expanded=True):
                if st.session_state.forecast_summary:
                    fs = st.session_state.forecast_summary
                    k1, k2, k3, k4 = st.columns(4)
                    k1.metric("Forecast Horizon", f"{fs['horizon']} Days")
                    k2.metric("Forecast End", str(fs['end_date']))
                    k3.metric("Predicted Avg", f"{fs['avg_future']:,.0f}")
                    k4.metric("Growth Trend", f"{fs['growth_pct']:.1%}", delta_color="normal")
                
                if st.session_state.anomalies_count is not None:
                    st.divider()
                    mk_a1, mk_a2 = st.columns(2)
                    a_count = st.session_state.anomalies_count
                    a_contam = st.session_state.last_contamination
                    mk_a1.metric("Anomalies Detected", str(a_count), delta="Action Required" if a_count > 0 else "Normal", delta_color="inverse")
                    mk_a2.metric("Model Sensitivity", f"{a_contam:.0%}")

        # Main KPIs
        total_val = df_filtered['value'].sum()
        daily_sums = df_filtered.groupby('date')['value'].sum()
        avg_daily_val = daily_sums.mean() if not daily_sums.empty else 0
        uniq_s = df_filtered['state'].nunique()
        uniq_d = df_filtered['district'].nunique()
        
        st.markdown("<br>", unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric(f"Total {selected_metric}", f"{total_val:,.0f}")
        c2.metric("Avg Daily Volume", f"{avg_daily_val:,.0f}")
        c3.metric("States Covered", uniq_s)
        c4.metric("Districts Covered", uniq_d)
        
        st.markdown("<hr style='border-top: 1px dotted #ccc;'>", unsafe_allow_html=True)
        
        # --- B) EDA IMPROVEMENTS ---
        st.subheader("📊 Exploratory Data Analysis")
        eda1, eda2 = st.tabs(["Univariate & Bivariate", "Advanced Heatmaps"])
        
        with eda1:
            col_eda1, col_eda2 = st.columns(2)
            with col_eda1:
                st.markdown("**Distribution of Metric**")
                fig_hist = px.histogram(df_filtered, x='value', nbins=30, title=f"Distribution - {selected_metric}", color_discrete_sequence=['#0c2d48'])
                fig_hist.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig_hist, use_container_width=True)
            
            with col_eda2:
                st.markdown("**Top 10 States**")
                state_agg = df_filtered.groupby('state')['value'].sum().reset_index().nlargest(10, 'value').sort_values('value')
                fig_bar = px.bar(state_agg, y='state', x='value', orientation='h', title="Top States", color='value', color_continuous_scale='Blues')
                fig_bar.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig_bar, use_container_width=True)

        with eda2:
            st.markdown("**State vs Month Intensity**")
            # Trivariate: State x Month x Value
            hm_data = df_filtered.groupby(['state', 'month_name'])['value'].sum().reset_index()
            # Sort months correctly
            month_order = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
            
            fig_hm = px.density_heatmap(hm_data, x='month_name', y='state', z='value', 
                                        category_orders={'month_name': month_order},
                                        title=f"Heatmap: {selected_metric} Intensity",
                                        color_continuous_scale='Viridis')
            fig_hm.update_layout(paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_hm, use_container_width=True)
            
        # --- KEY FINDINGS & RECOMMENDATIONS ---
        st.divider()
        kf_col, rec_col = st.columns(2)
        
        with kf_col:
            st.subheader("🔍 Key Findings")
            # Auto-generate findings
            max_state = state_agg.iloc[-1]['state'] if not state_agg.empty else "N/A"
            peak_month = df_filtered.groupby('month_name')['value'].sum().idxmax() if not df_filtered.empty else "N/A"
            trend_slope = "Stable"
            if not daily_sums.empty and len(daily_sums) > 1:
                slope = (daily_sums.iloc[-1] - daily_sums.iloc[0]) / len(daily_sums)
                if slope > 0: trend_slope = "Increasing 📈"
                elif slope < 0: trend_slope = "Decreasing 📉"
            
            st.success(f"**Dominant State**: {max_state} leads in volume.")
            st.info(f"**Peak Activity**: Observed in **{peak_month}**.")
            st.warning(f"**Overall Trend**: {trend_slope} over selected period.")
            
        with rec_col:
            st.subheader("💡 Strategic Recommendations")
            st.markdown(f"""
            1. **Resource Allocation**: Increase manpower in **{max_state}** during **{peak_month}** to handle peak load.
            2. **Process Optimization**: If trend is decreasing, investigate potential bottlenecks or reporting delays.
            3. **Outlier Management**: Investigate the **{n_outliers}** statistical outliers for potential fraud or data entry errors.
            """)

    with t2:
        st.subheader("🗓️ Temporal Patterns & Trends")
        
        tab_trend1, tab_trend2 = st.tabs(["Daily & Comparison", "Seasonal Analysis"])
        
        with tab_trend1:
            if not df_filtered.empty:
                daily = df_filtered.groupby('date')['value'].sum().reset_index()
                fig = px.line(daily, x='date', y='value', markers=True, title=f"Daily Trend: {selected_metric}", template="plotly_white")
                fig.update_traces(line_color='#0c2d48', line_width=2)
                st.plotly_chart(fig, use_container_width=True)
                
                # Compare Mode
                st.markdown("### 🆚 Compare Entities")
                st.info("Select two districts to compare their trends.")
                c_col1, c_col2 = st.columns(2)
                
                # Get list of districts
                all_dists = sorted(df_filtered['district'].unique().tolist())
                if len(all_dists) > 1:
                    d1 = c_col1.selectbox("Entity A", all_dists, index=0)
                    d2 = c_col2.selectbox("Entity B", all_dists, index=1 if len(all_dists)>1 else 0)
                    
                    df_comp = df_filtered[df_filtered['district'].isin([d1, d2])]
                    df_comp_agg = df_comp.groupby(['date', 'district'])['value'].sum().reset_index()
                    fig_comp = px.line(df_comp_agg, x='date', y='value', color='district', title=f"Comparison: {d1} vs {d2}")
                    st.plotly_chart(fig_comp, use_container_width=True)
                else:
                    st.caption("Not enough districts to compare.")

        with tab_trend2:
            st.markdown("**Seasonality Analysis**")
            col_s1, col_s2 = st.columns(2)
            
            # Monthly Aggregation
            monthly = df_filtered.groupby('month_name', sort=False)['value'].sum().reset_index()
             # Sort months correctly
            month_order = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
            
            with col_s1:
                 fig_mon = px.bar(monthly, x='month_name', y='value', category_orders={'month_name': month_order}, 
                                  title="Monthly Volume", color_discrete_sequence=['#2a9d8f'])
                 st.plotly_chart(fig_mon, use_container_width=True)
            
            # Weekday Aggregation
            weekday_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
            weekday_agg = df_filtered.groupby('weekday_name')['value'].sum().reset_index()
            with col_s2:
                 fig_wd = px.bar(weekday_agg, x='weekday_name', y='value', category_orders={'weekday_name': weekday_order},
                                 title="Day of Week Analysis", color_discrete_sequence=['#e9c46a'])
                 st.plotly_chart(fig_wd, use_container_width=True)

    with t3:
        st.subheader("Predictive Analytics")
        st.markdown(f"Forecasting model for: **{selected_metric}** using *Prophet*.")
        
        # --- PREPROCESSING & SMOOTHING ---
        use_smoothing = st.checkbox("Apply Moving Average Smoothing (Reduce Noise)")
        days = st.slider("Forecast Horizon (Days)", 1, 90, 30)
        
        if st.button("Generate Forecast", type="primary"):
            with st.spinner("Refining Time-Series & Initializing Prophet..."):
                try:
                    # 1. Group & Sort
                    df_agg = df_filtered.groupby('date')['value'].sum().sort_index()
                    
                    # 2. Strict Daily Reindexing (Fill Gaps)
                    if not df_agg.empty:
                        full_idx = pd.date_range(start=df_agg.index.min(), end=df_agg.index.max(), freq='D')
                        df_reindexed = df_agg.reindex(full_idx, fill_value=0).reset_index()
                        df_reindexed.columns = ['ds', 'y']
                    else:
                        st.error("No data available for forecasting.")
                        st.stop()
                    
                    # 3. Data Quality Info
                    unique_days = len(df_reindexed)
                    filled_zeros = (df_reindexed['y'] == 0).sum()
                    missingness_pct = (filled_zeros / unique_days) * 100 if unique_days > 0 else 0
                    
                    st.info(f"📊 **Data Quality**: {unique_days} total days. {filled_zeros} missing dates filled with 0 ({missingness_pct:.1f}% sparse).")
                    
                    # 4. Smoothing (Optional)
                    if use_smoothing:
                        df_reindexed['y'] = df_reindexed['y'].rolling(window=7, min_periods=1, center=True).mean()
                    
                    # 5. Sparse Data Warning
                    if unique_days < 30:
                        st.warning("⚠️ Short history (<30 days). Forecast may be unstable. Try expanding date range.")

                    if unique_days < 10:
                        st.error("❌ Insufficient data (<10 days). Cannot fit model.")
                    else:
                        # 6. Prophet Configuration (Anti-Zigzag)
                        m = Prophet(
                            daily_seasonality=False,
                            weekly_seasonality=True,
                            yearly_seasonality=False,
                            seasonality_mode='additive',
                            changepoint_prior_scale=0.05
                        )
                        
                        m.fit(df_reindexed)
                        
                        future = m.make_future_dataframe(periods=days)
                        fcst = m.predict(future)
                        
                        # Fix negative forecasts
                        fcst['yhat'] = fcst['yhat'].clip(lower=0)
                        fcst['yhat_lower'] = fcst['yhat_lower'].clip(lower=0)
                        fcst['yhat_upper'] = fcst['yhat_upper'].clip(lower=0)
                        
                        forecast_future = fcst.tail(days)
                        avg_future = forecast_future['yhat'].mean()
                        total_future = forecast_future['yhat'].sum()
                        
                        last_n_actual = df_reindexed.tail(days)
                        avg_past = last_n_actual['y'].mean() if not last_n_actual.empty else 0
                        
                        growth_pct = 0
                        if avg_past > 0:
                            growth_pct = (avg_future - avg_past) / avg_past
                        
                        uncertainty = (forecast_future['yhat_upper'] - forecast_future['yhat_lower']).mean()
                        
                        st.session_state.last_forecast_days = days
                        st.session_state.forecast_end_date = fcst['ds'].max().date()
                        st.session_state.forecast_uncertainty = uncertainty
                        st.session_state.forecast_summary = {
                            'horizon': days,
                            'end_date': st.session_state.forecast_end_date,
                            'avg_future': avg_future,
                            'total_future': total_future,
                            'growth_pct': growth_pct,
                            'uncertainty': uncertainty,
                        }
                        
                        st.success("Forecast Model Generated Successfully")
                        
                        col_f1, col_f2, col_f3 = st.columns(3)
                        col_f1.metric("Predicted Total Volume", f"{total_future:,.0f}")
                        col_f2.metric("Avg Daily Predicted", f"{avg_future:,.0f}")
                        col_f3.metric("Expected Growth", f"{growth_pct:.1%}")
                        
                        fig_forecast = go.Figure()
                        fig_forecast.add_trace(go.Scatter(x=df_reindexed['ds'], y=df_reindexed['y'], name='Historical (Smoothed)' if use_smoothing else 'Historical', mode='lines', line=dict(color='#264653')))
                        fig_forecast.add_trace(go.Scatter(x=fcst['ds'], y=fcst['yhat'], name='Forecast', line=dict(dash='dash', color='#e76f51')))
                        fig_forecast.add_trace(go.Scatter(x=fcst['ds'], y=fcst['yhat_upper'], line=dict(width=0), showlegend=False))
                        fig_forecast.add_trace(go.Scatter(x=fcst['ds'], y=fcst['yhat_lower'], fill='tonexty', fillcolor='rgba(231, 111, 81, 0.2)', line=dict(width=0), name='Confidence Interval'))
                        
                        fig_forecast.update_layout(title="Volume Forecast", hovermode="x unified", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                        st.plotly_chart(fig_forecast, use_container_width=True)
                        
                        # Interpretation Section
                        st.markdown("### 🧠 Model Interpretation & Strategy")
                        st.info(f"""
                        **Forecast Horizon**: {days} days ahead.
                        **Expected Growth**: {growth_pct:.1%}.
                        **Operational Recommendation**:
                        * If predicted volume exceeds daily capacity, **pre-allocate staff** for the next {days} days.
                        * {'⚠️ High Uncertainty Detected - monitor daily.' if uncertainty > avg_future*0.2 else '✅ Low Uncertainty - reliable forecast.'}
                        """)
                        
                        st.subheader("Forecast Data Table")
                        st.dataframe(fcst[['ds', 'yhat', 'yhat_lower', 'yhat_upper']].tail(days))
                        
                except Exception as e:
                    st.error(f"Model Error: {e}")

    with t4:
        st.subheader("Statistical Anomaly Detection")
        st.info("Unsupervised learning (Isolation Forest) to detect unusual patterns.")
        
        # --- DEFINITIONS ---
        with st.expander("ℹ️ How this works (Methodology)", expanded=False):
            st.markdown("""
            **Isolation Forest** detects anomalies by randomly selecting a feature and then randomly selecting a split value.
            *   **Anomaly (-1)**: Points that are easier to isolate (few splits needed) are likely anomalies.
            *   **Score**: The lower the score (more negative), the more abnormal the data point.
            *   **Contamination**: The expected percentage of anomalies in the dataset.
            """)
        
        contam = st.slider("Sensitivity Threshold (Contamination)", 0.01, 0.20, 0.05)
        
        current_context = {
            'cat': selected_category,
            'st': selected_state,
            'dst': selected_district,
            'met': selected_metric,
            'dr': str(date_range)
        }
        
        if st.button("Run Anomaly Scan", type="primary"):
            df_agg = df_filtered.groupby('date')['value'].sum()
            
            # Robust Time Series
            df_resampled = df_agg.resample('D').sum().fillna(0).reset_index()
            unique_days = len(df_resampled)
            
            if unique_days < 20:
                st.warning(f"⚠️ Current selection has only {unique_days} days of data. Need ≥ 20 days. Select broader filters or larger date range.")
            else:
                iso = IsolationForest(contamination=contam, random_state=42)
                X = df_resampled[['value']]
                df_resampled['anomaly'] = iso.fit_predict(X)
                df_resampled['score'] = iso.decision_function(X)
                
                anoms = df_resampled[df_resampled['anomaly'] == -1]
                
                st.session_state.last_contamination = contam
                st.session_state.anomalies_count = len(anoms)
                st.session_state.anomalies_df = anoms
                st.session_state.anomalies_context = current_context
                
                st.success(f"Scan complete. Found {len(anoms)} anomalies.")
                
        # --- Visualization ---
        anomalies_stored = st.session_state.get('anomalies_df')
        context_stored = st.session_state.get('anomalies_context')
        
        df_curr = df_filtered.groupby('date')['value'].sum().reset_index()
        fig_anom = px.line(df_curr, x='date', y='value', title="Transaction Volume Trace")
        fig_anom.update_traces(line_color='#2a9d8f')
        
        can_overlay = False
        if anomalies_stored is not None and not anomalies_stored.empty:
            if context_stored == current_context:
                can_overlay = True
            else:
                st.warning("⚠️ Displayed anomalies belong to a previous filter set. Re-run scan to update.")
        
        if can_overlay:
             fig_anom.add_trace(go.Scatter(
                 x=anomalies_stored['date'], y=anomalies_stored['value'],
                 mode='markers', name='Anomaly',
                 marker=dict(color='#e63946', size=12, symbol='x')
             ))
             st.plotly_chart(fig_anom, use_container_width=True)
             
             col_an1, col_an2 = st.columns([1, 1])
             with col_an1:
                 st.subheader("Identified Anomalies")
                 st.dataframe(anomalies_stored, use_container_width=True, height=300)
                 
             with col_an2:
                 st.subheader("🛠️ Root Cause Analysis (AI Assistant)")
                 # Simple rule-based explanation
                 avg_val = df_curr['value'].mean()
                 for _, row in anomalies_stored.iterrows():
                     val = row['value']
                     dt = row['date'].date()
                     if val > avg_val * 2:
                         st.error(f"**{dt}**: High Spike detected ({val:,.0f}). Possible Causes: Special Enrolment Drive, Backlog Clearance, or Data Entry Error.")
                     elif val < avg_val * 0.1:
                         st.warning(f"**{dt}**: Sudden Drop ({val:,.0f}). Possible Causes: Server Downtime, Holiday, or Connectivity Issues at Enrolment Centers.")
                     else:
                         st.info(f"**{dt}**: Statistical Deviation detected (Score: {row['score']:.2f}).")
        else:
             st.plotly_chart(fig_anom, use_container_width=True)
             if st.session_state.anomalies_count == 0:
                 st.info("No anomalies detected in the latest scan.")

    with t5:
        st.subheader("About This Dashboard")
        st.markdown("""
        ### 🚀 UIDAI Hackathon 2026 Submission
        
        #### 1. Problem Statement
        To create a next-generation analytical dashboard for UIDAI that provides deep insights into Aadhaar ecosystem activities, enabling data-driven decision-making through advanced visualization and predictive modelling.

        #### 2. Datasets Used
        *   **Biometric Updates**: Iris/Fingerprint update transactions.
        *   **Demographic Updates**: Name, Address, DoB corrections.
        *   **Enrolments**: New Aadhaar generation trends.
        *   *All data is anonymized and aggregated at district/state levels.*

        #### 3. Methodology & Tech Stack
        *   **Frontend**: Streamlit (Python) for rapid, interactive prototyping.
        *   **Data Processing**: Pandas for heavy-lifting, cleaning, and feature engineering.
        *   **Visualization**: Plotly Express/Graph Objects for interactive charts.
        *   **Forecasting**: Meta Prophet for robust time-series prediction (additive seasonality).
        *   **Anomaly Detection**: Scikit-Learn Isolation Forest for outlier detection.

        #### 4. Key Capabilities
        *   ✅ **Data Quality Engine**: Automated health check of incoming data streams.
        *   ✅ **Temporal Analytics**: Seasonality decomposition (Weekday/Monthly patterns).
        *   ✅ **Predictive & Prescriptive**: Forecasts coupled with operational recommendations.
        *   ✅ **Comparitive Analysis**: Side-by-side district performance review.

        #### 5. Impact & Applicability
        This tool empowers Regional Offices (ROs) to:
        *   Detect fraud or operational failures instantly.
        *   Plan manpower based on 30-day volume forecasts.
        *   Identify low-performing districts for targeted intervention.

        ---
        **Privacy Compliance**: Zero PII processed. Adheres to Aadhaar Act 2016 guidelines for data analytics.
        """)
        
        col_ab1, col_ab2 = st.columns(2)
        with col_ab1:
            try:
                st.image("assets/aadhaar_banner.png", width=250)
            except:
                st.write("UIDAI Logo")
        with col_ab2:
             st.caption("Version 2.3.0 (Hackathon Edition)")
             st.caption("Developed by: Team Antigravity")

    st.markdown("""
        <div class="footer">
             UIDAI Hackathon 2026 | Analysis | Forecasting | Impact
        </div>
    """, unsafe_allow_html=True)

# --- Main App Controller ---
if st.session_state.auth_stage == 'login':
    render_login()
elif st.session_state.auth_stage == 'otp':
    render_otp()
elif st.session_state.auth_stage == 'biometric':
    render_biometric()
elif st.session_state.auth_stage == 'dashboard':
    render_dashboard()
