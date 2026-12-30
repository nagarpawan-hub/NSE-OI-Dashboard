import io
import json
import math
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from urllib.parse import quote_plus
import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components

# -----------------------------------------------------------------------------
# PAGE CONFIGURATION & DARK CYBER-TERMINAL STYLING (AS PER GIF)
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="PASR - NSE Participant-Wise OI Strategy Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        /* Core Dark Terminal Theme */
        .stApp {
            background-color: #060b16;
            color: #e2e8f0;
        }
        section[data-testid="stSidebar"] {
            background-color: #0a1122;
            border-right: 1px solid #1e293b;
        }
        section[data-testid="stSidebar"] * {
            color: #e2e8f0;
        }
        .block-container {
            padding-top: 0.75rem;
            padding-bottom: 2.2rem;
            max-width: 1480px;
        }
        div[data-testid="stMetricValue"] {
            font-size: 1.25rem;
            font-weight: 800;
            color: #f8fafc;
        }
        div[data-testid="stMetricLabel"] {
            color: #94a3b8 !important;
            font-weight: 600;
        }
        div[data-testid="stMetricDelta"] {
            font-weight: 700;
        }

        /* Scrolling Top Ticker Bar */
        .ticker-wrap {
            width: 100%;
            overflow: hidden;
            background: linear-gradient(90deg, #091121 0%, #0d1930 50%, #091121 100%);
            border: 1px solid #1e293b;
            border-radius: 8px;
            padding: 6px 0;
            margin-bottom: 0.75rem;
            white-space: nowrap;
        }
        .ticker-move {
            display: inline-block;
            padding-left: 100%;
            animation: pasr-ticker 42s linear infinite;
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
            font-size: 0.78rem;
            color: #cbd5e1;
        }
        .ticker-move:hover {
            animation-play-state: paused;
        }
        @keyframes pasr-ticker {
            0% { transform: translate3d(0, 0, 0); }
            100% { transform: translate3d(-100%, 0, 0); }
        }
        .tk-item { margin-right: 24px; }
        .tk-sym { color: #f8fafc; font-weight: 700; }
        .tk-up { color: #34d399; font-weight: 700; }
        .tk-dn { color: #f87171; font-weight: 700; }

        /* Command-Center Header */
        .cmd-header {
            background: linear-gradient(135deg, #0b1326 0%, #101d38 100%);
            border: 1px solid #1e3a5f;
            border-radius: 12px;
            padding: 0.9rem 1.15rem;
            margin-bottom: 0.85rem;
            box-shadow: 0 0 22px rgba(6, 182, 212, 0.12);
        }
        .main-headline {
            font-size: 1.32rem;
            font-weight: 900;
            color: #38bdf8;
            letter-spacing: 0.4px;
            margin-bottom: 0.2rem;
            line-height: 1.25;
            text-shadow: 0 0 14px rgba(56, 189, 248, 0.35);
        }
        .sub-headline {
            font-size: 0.76rem;
            color: #94a3b8;
            letter-spacing: 1.1px;
            font-weight: 600;
            text-transform: uppercase;
        }
        .section-header {
            font-size: 1.04rem;
            font-weight: 800;
            color: #38bdf8;
            margin-top: 1.35rem;
            margin-bottom: 0.7rem;
            border-bottom: 2px solid #0ea5e9;
            padding-bottom: 5px;
            letter-spacing: 0.3px;
        }

        /* Bias Banner & VIX Envelope */
        .bias-banner {
            padding: 0.95rem 1.15rem;
            border-radius: 12px;
            margin-bottom: 1rem;
            border: 1px solid;
            border-left-width: 6px;
        }
        .bias-bullish {
            background: linear-gradient(135deg, rgba(16, 185, 129, 0.14), rgba(6, 78, 59, 0.22));
            border-color: #10b981;
            color: #d1fae5;
        }
        .bias-bearish {
            background: linear-gradient(135deg, rgba(239, 68, 68, 0.15), rgba(127, 29, 29, 0.22));
            border-color: #ef4444;
            color: #fee2e2;
        }
        .bias-neutral {
            background: linear-gradient(135deg, rgba(245, 158, 11, 0.14), rgba(120, 53, 15, 0.22));
            border-color: #f59e0b;
            color: #fef3c7;
        }
        .vix-strip {
            margin-top: 8px;
            padding: 8px 11px;
            border-radius: 8px;
            background-color: rgba(15, 23, 42, 0.78);
            border: 1px solid rgba(148, 163, 184, 0.22);
            font-size: 0.84rem;
            line-height: 1.45;
            color: #e2e8f0;
        }
        .env-bar {
            height: 7px;
            border-radius: 999px;
            background: linear-gradient(90deg, #10b981 0%, #38bdf8 50%, #ef4444 100%);
            margin: 6px 0 4px 0;
            position: relative;
        }

        /* Telemetry Strip */
        .tele-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 10px;
            margin-bottom: 1rem;
        }
        @media (min-width: 900px) {
            .tele-grid {
                grid-template-columns: repeat(4, minmax(0, 1fr));
            }
        }
        .tele-card {
            background: linear-gradient(180deg, #0d1629 0%, #09101f 100%);
            border: 1px solid #1e293b;
            border-radius: 12px;
            padding: 0.75rem 0.9rem;
            color: #e2e8f0;
        }
        .tele-title {
            font-size: 0.7rem;
            font-weight: 800;
            color: #38bdf8;
            letter-spacing: 0.9px;
            text-transform: uppercase;
            margin-bottom: 6px;
        }
        .bar-track {
            width: 100%;
            height: 6px;
            background: #1e293b;
            border-radius: 999px;
            overflow: hidden;
            margin: 4px 0;
        }
        .bar-fill-green { height: 100%; background: #10b981; border-radius: 999px; }
        .bar-fill-red { height: 100%; background: #ef4444; border-radius: 999px; }
        .bar-fill-cyan { height: 100%; background: #38bdf8; border-radius: 999px; }

        /* Strict 2-Column Square-Box Grid on Mobile */
        .mkt-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 10px;
            margin-bottom: 1rem;
        }
        @media (min-width: 1050px) {
            .mkt-grid {
                grid-template-columns: repeat(3, minmax(0, 1fr));
            }
        }
        .mkt-card {
            border-radius: 12px;
            padding: 0.78rem 0.85rem;
            background: linear-gradient(160deg, #0e182d 0%, #091020 100%);
            border: 1px solid #1e293b;
            box-shadow: 0 4px 14px rgba(0, 0, 0, 0.35);
            color: #f8fafc;
            min-height: 162px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            box-sizing: border-box;
            overflow: hidden;
        }
        .mkt-card-bull {
            border-color: rgba(16, 185, 129, 0.65);
            box-shadow: 0 0 16px rgba(16, 185, 129, 0.14);
        }
        .mkt-card-bear {
            border-color: rgba(239, 68, 68, 0.65);
            box-shadow: 0 0 16px rgba(239, 68, 68, 0.16);
        }
        .mkt-card-neut {
            border-color: rgba(56, 189, 248, 0.45);
        }

        /* Participant & Strategy Dark Cards */
        .p-card {
            border-radius: 12px;
            padding: 0.9rem 1rem;
            border: 1px solid #1e293b;
            background: linear-gradient(160deg, #0f192f 0%, #0a1120 100%);
            box-shadow: 0 2px 10px rgba(0, 0, 0, 0.3);
            height: 100%;
            color: #e2e8f0;
            margin-bottom: 0.6rem;
        }

        /* Dedicated Prop (Pro) Desk Window */
        .prop-window {
            background: linear-gradient(145deg, #0b162c 0%, #091020 100%);
            border: 1.5px solid #f59e0b;
            border-radius: 14px;
            padding: 0.95rem 1.05rem;
            margin-bottom: 1.1rem;
            box-shadow: 0 0 22px rgba(245, 158, 11, 0.14);
        }
        .prop-window-title {
            font-size: 1.06rem;
            font-weight: 900;
            color: #fbbf24;
            letter-spacing: 0.35px;
            margin-bottom: 4px;
        }
        .prop-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 10px;
            margin: 0.65rem 0 0.85rem 0;
        }
        @media (min-width: 960px) {
            .prop-grid {
                grid-template-columns: repeat(4, minmax(0, 1fr));
            }
        }
        .prop-box {
            background: linear-gradient(160deg, #101d38 0%, #0a1224 100%);
            border: 1px solid #334155;
            border-radius: 10px;
            padding: 0.72rem 0.82rem;
            color: #f8fafc;
        }
        .prop-box-bull { border-color: rgba(16, 185, 129, 0.65); }
        .prop-box-bear { border-color: rgba(239, 68, 68, 0.65); }
        .prop-box-warn { border-color: rgba(245, 158, 11, 0.65); }

        /* Global Risk & F&O News Alert Rows */
        .news-panel {
            background: #0b1324;
            border: 1px solid #1e293b;
            border-radius: 12px;
            padding: 0.85rem 0.95rem;
            margin-bottom: 0.85rem;
        }
        .news-row {
            display: flex;
            align-items: flex-start;
            gap: 10px;
            padding: 8px 10px;
            border-radius: 8px;
            background: #101b33;
            border: 1px solid #1e293b;
            margin-bottom: 7px;
        }
        .score-pill {
            min-width: 48px;
            text-align: center;
            padding: 3px 6px;
            border-radius: 6px;
            font-family: ui-monospace, monospace;
            font-size: 0.78rem;
            font-weight: 800;
        }
        .score-neg { background: rgba(239, 68, 68, 0.22); color: #fca5a5; border: 1px solid rgba(239, 68, 68, 0.5); }
        .score-pos { background: rgba(16, 185, 129, 0.22); color: #6ee7b7; border: 1px solid rgba(16, 185, 129, 0.5); }
        .score-neu { background: rgba(148, 163, 184, 0.18); color: #cbd5e1; border: 1px solid rgba(148, 163, 184, 0.4); }
        .cat-tag {
            display: inline-block;
            font-size: 0.65rem;
            font-weight: 800;
            letter-spacing: 0.6px;
            text-transform: uppercase;
            padding: 1px 6px;
            border-radius: 4px;
            background: rgba(56, 189, 248, 0.16);
            color: #7dd3fc;
            margin-bottom: 2px;
        }
        .sector-strip {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-bottom: 10px;
        }
        .sector-pill {
            padding: 5px 10px;
            border-radius: 8px;
            font-size: 0.74rem;
            font-weight: 800;
            border: 1px solid;
            letter-spacing: 0.3px;
        }
        .sector-bear { background: rgba(239, 68, 68, 0.15); border-color: rgba(239, 68, 68, 0.45); color: #fca5a5; }
        .sector-bull { background: rgba(16, 185, 129, 0.15); border-color: rgba(16, 185, 129, 0.45); color: #6ee7b7; }
        .sector-neut { background: rgba(148, 163, 184, 0.14); border-color: rgba(148, 163, 184, 0.4); color: #cbd5e1; }

        /* Badges */
        .badge {
            display: inline-block;
            padding: 2px 7px;
            border-radius: 999px;
            font-size: 0.68rem;
            font-weight: 800;
            letter-spacing: 0.25px;
        }
        .badge-bull { background-color: rgba(16, 185, 129, 0.2); color: #6ee7b7; border: 1px solid rgba(16, 185, 129, 0.45); }
        .badge-bear { background-color: rgba(239, 68, 68, 0.2); color: #fca5a5; border: 1px solid rgba(239, 68, 68, 0.45); }
        .badge-neut { background-color: rgba(148, 163, 184, 0.2); color: #cbd5e1; border: 1px solid rgba(148, 163, 184, 0.4); }
        .badge-cyan { background-color: rgba(6, 182, 212, 0.2); color: #67e8f9; border: 1px solid rgba(6, 182, 212, 0.45); }
        .badge-wknd { background-color: rgba(139, 92, 246, 0.25); color: #ddd6fe; border: 1px solid rgba(139, 92, 246, 0.5); }

        /* Strategy Table (Dark Theme) */
        .strategy-table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 0.5rem;
            margin-bottom: 1rem;
            background-color: #0b1324;
            border: 1px solid #1e293b;
            border-radius: 10px;
            overflow: hidden;
            font-size: 0.88rem;
            color: #e2e8f0;
        }
        .strategy-table th {
            background-color: #13203b;
            color: #38bdf8;
            text-align: left;
            padding: 10px 12px;
            font-weight: 800;
            font-size: 0.84rem;
            border-bottom: 1px solid #1e3a5f;
        }
        .strategy-table td {
            padding: 10px 12px;
            border-bottom: 1px solid #1e293b;
            vertical-align: top;
            line-height: 1.5;
            white-space: normal;
        }
        .strategy-table tr:last-child td { border-bottom: none; }
        .strategy-table tr:nth-child(even) { background-color: #0f1a31; }
        .strat-name { font-weight: 800; color: #f8fafc; }

        /* High-Contrast Dark Overrides for Native Streamlit Widgets */
        header[data-testid="stHeader"] {
            background-color: #060b16 !important;
            color: #f8fafc !important;
        }
        header[data-testid="stHeader"] button,
        header[data-testid="stHeader"] svg {
            color: #e2e8f0 !important;
            fill: #e2e8f0 !important;
        }
        div[data-testid="stExpander"] {
            background-color: #0b1324 !important;
            border: 1px solid #334155 !important;
            border-radius: 10px !important;
            overflow: hidden;
        }
        div[data-testid="stExpander"] details {
            background-color: #0b1324 !important;
            border: none !important;
        }
        div[data-testid="stExpander"] summary,
        div[data-testid="stExpander"] summary:hover,
        .streamlit-expanderHeader {
            background-color: #13203b !important;
            color: #f8fafc !important;
            font-weight: 700 !important;
            border-bottom: 1px solid #1e3a5f !important;
        }
        div[data-testid="stExpander"] summary p,
        div[data-testid="stExpander"] summary span,
        div[data-testid="stExpander"] summary div {
            color: #f8fafc !important;
            font-weight: 700 !important;
        }
        div[data-testid="stExpander"] summary svg {
            color: #38bdf8 !important;
            fill: #38bdf8 !important;
        }
        div[data-testid="stExpanderDetails"] {
            background-color: #0b1324 !important;
            color: #e2e8f0 !important;
        }
        .stApp p, .stApp li, .stApp label,
        div[data-testid="stMarkdownContainer"] p,
        div[data-testid="stMarkdownContainer"] strong {
            color: #f1f5f9;
        }
        div[data-testid="stCaptionContainer"] p,
        .stCaption {
            color: #cbd5e1 !important;
        }
        div[data-testid="stButton"] > button,
        div[data-testid="stDownloadButton"] > button {
            background-color: #0f2942 !important;
            color: #f8fafc !important;
            border: 1px solid #0ea5e9 !important;
            font-weight: 700 !important;
            border-radius: 8px !important;
        }
        div[data-testid="stButton"] > button:hover,
        div[data-testid="stDownloadButton"] > button:hover {
            background-color: #0369a1 !important;
            color: #ffffff !important;
            border-color: #38bdf8 !important;
        }
        div[data-testid="stButton"] > button p,
        div[data-testid="stDownloadButton"] > button p {
            color: #f8fafc !important;
        }
        button[data-baseweb="tab"] {
            background-color: #0d1629 !important;
            color: #cbd5e1 !important;
            border-radius: 8px 8px 0 0 !important;
            padding: 8px 14px !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            background-color: #13203b !important;
            color: #38bdf8 !important;
            border-bottom: 2px solid #38bdf8 !important;
        }
        button[data-baseweb="tab"] p {
            color: inherit !important;
            font-weight: 700 !important;
        }
        div[data-baseweb="select"] > div,
        div[data-baseweb="input"] > div,
        div[data-baseweb="base-input"] {
            background-color: #0f172a !important;
            color: #f8fafc !important;
            border-color: #334155 !important;
        }
        div[data-baseweb="select"] span,
        div[data-baseweb="select"] div,
        div[data-baseweb="input"] input,
        div[data-baseweb="base-input"] input {
            color: #f8fafc !important;
            -webkit-text-fill-color: #f8fafc !important;
        }
        div[data-baseweb="select"] svg {
            fill: #38bdf8 !important;
            color: #38bdf8 !important;
        }
        ul[data-baseweb="menu"],
        div[data-baseweb="popover"] > div {
            background-color: #0f172a !important;
            border: 1px solid #334155 !important;
        }
        li[role="option"] {
            background-color: #0f172a !important;
            color: #f8fafc !important;
        }
        li[role="option"]:hover,
        li[role="option"][aria-selected="true"] {
            background-color: #1e3a5f !important;
            color: #38bdf8 !important;
        }
        div[data-testid="stRadio"] label p {
            color: #f1f5f9 !important;
        }
        div[data-testid="stAlert"] {
            background-color: #101b33 !important;
            color: #f1f5f9 !important;
            border: 1px solid #334155 !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

IST = timezone(timedelta(hours=5, minutes=30))
NOW_IST = datetime.now(IST)
IS_WEEKEND = NOW_IST.weekday() >= 5

PARTICIPANTS = ["FII", "Pro", "Client", "DII"]
DISPLAY_NAMES = {"Client": "CLIENTS (Retail)", "DII": "DII", "FII": "FII", "Pro": "PROP (Pro)"}
SHORT_NAMES = {"Client": "CLIENTS", "DII": "DII", "FII": "FII", "Pro": "PROP"}
COLOR_MAP = {
    "CLIENTS": "#38BDF8",
    "FII": "#EF4444",
    "PROP": "#F59E0B",
    "DII": "#10B981",
}

REFRESH_OPTIONS = {
    "Every 5 Min (Default)": 300,
    "Every 1 Min": 60,
    "Every 3 Min": 180,
    "Every 10 Min": 600,
    "Every 15 Min": 900,
    "Every 30 Min": 1800,
    "Off (Manual Only)": 0,
}

# -----------------------------------------------------------------------------
# 0. FALLBACK DATA, MARKET UNIVERSE & F&O STOCK INTELLIGENCE LIST
# -----------------------------------------------------------------------------
def build_builtin_fallback_df(num_days: int = 66) -> pd.DataFrame:
    dates = pd.bdate_range(end=datetime.now().date(), periods=max(num_days, 22))
    records = []
    for i, dt in enumerate(dates):
        wave = math.sin(i * 0.45)
        fii_fl = int(42000 + 8000 * wave + (i % 3) * 1200)
        fii_fs = int(120000 - 9000 * wave)
        pro_fl = int(32000 + 4500 * math.cos(i * 0.5))
        pro_fs = int(38000 - 3500 * math.cos(i * 0.5))
        dii_fl = int(58000 + 1500 * math.sin(i * 0.2))
        dii_fs = int(40000 - 1000 * math.sin(i * 0.2))
        cli_fl = int(170000 - 10000 * wave)
        cli_fs = int(95000 + 10000 * wave)

        fii_cl, fii_cs = int(660000 + 40000 * wave), int(790000 - 35000 * wave)
        fii_pl, fii_ps = int(980000 - 45000 * wave), int(760000 + 30000 * wave)
        pro_cl, pro_cs = int(1050000 + 30000 * math.cos(i * 0.4)), int(1090000 - 25000 * math.cos(i * 0.4))
        pro_pl, pro_ps = int(1240000 - 30000 * math.cos(i * 0.4)), int(1370000 + 25000 * math.cos(i * 0.4))
        dii_cl, dii_cs = 11500, 2300
        dii_pl, dii_ps = 46000, 82000
        cli_cl, cli_cs = int(3750000 - 60000 * wave), int(3580000 + 50000 * wave)
        cli_pl, cli_ps = int(4000000 + 50000 * wave), int(3720000 - 50000 * wave)

        records.extend([
            {"Date": dt, "Client Type": "Client", "Future Index Long": cli_fl, "Future Index Short": cli_fs, "Option Index Call Long": cli_cl, "Option Index Call Short": cli_cs, "Option Index Put Long": cli_pl, "Option Index Put Short": cli_ps},
            {"Date": dt, "Client Type": "FII", "Future Index Long": fii_fl, "Future Index Short": fii_fs, "Option Index Call Long": fii_cl, "Option Index Call Short": fii_cs, "Option Index Put Long": fii_pl, "Option Index Put Short": fii_ps},
            {"Date": dt, "Client Type": "Pro", "Future Index Long": pro_fl, "Future Index Short": pro_fs, "Option Index Call Long": pro_cl, "Option Index Call Short": pro_cs, "Option Index Put Long": pro_pl, "Option Index Put Short": pro_ps},
            {"Date": dt, "Client Type": "DII", "Future Index Long": dii_fl, "Future Index Short": dii_fs, "Option Index Call Long": dii_cl, "Option Index Call Short": dii_cs, "Option Index Put Long": dii_pl, "Option Index Put Short": dii_ps},
        ])
    df = pd.DataFrame(records)
    df["Date"] = pd.to_datetime(df["Date"])
    return df.sort_values(["Date", "Client Type"]).reset_index(drop=True)

MARKET_UNIVERSE = [
    {"Group": "Indian Indices", "Name": "Nifty 50", "Symbol": "^NSEI", "Unit": "pts", "Fallback": 25280.40, "FallbackPct": -0.96},
    {"Group": "Indian Indices", "Name": "Sensex", "Symbol": "^BSESN", "Unit": "pts", "Fallback": 82179.20, "FallbackPct": -0.95},
    {"Group": "Indian Indices", "Name": "Bank Nifty", "Symbol": "^NSEBANK", "Unit": "pts", "Fallback": 52977.10, "FallbackPct": -0.02},
    {"Group": "Indian Indices", "Name": "Midcap Nifty", "Symbol": "NIFTY_MID_SELECT.NS", "Unit": "pts", "Fallback": 13415.80, "FallbackPct": 0.44},
    {"Group": "Indian Indices", "Name": "Fin Nifty", "Symbol": "NIFTY_FIN_SERVICE.NS", "Unit": "pts", "Fallback": 27180.40, "FallbackPct": 0.27},
    {"Group": "Indian Indices", "Name": "India VIX", "Symbol": "^INDIAVIX", "Unit": "%", "Fallback": 12.66, "FallbackPct": -3.19},
    {"Group": "Core Macro & Crypto", "Name": "Crude Oil (Brent)", "Symbol": "BZ=F", "Unit": "$/bbl", "Fallback": 90.80, "FallbackPct": 0.17},
    {"Group": "Core Macro & Crypto", "Name": "Gold Spot", "Symbol": "GC=F", "Unit": "$/oz", "Fallback": 3646.70, "FallbackPct": 0.78},
    {"Group": "Core Macro & Crypto", "Name": "Silver Spot", "Symbol": "SI=F", "Unit": "$/oz", "Fallback": 42.42, "FallbackPct": 2.32},
    {"Group": "Core Macro & Crypto", "Name": "Bitcoin (BTC)", "Symbol": "COINGECKO_BTC", "Unit": "$/BTC", "Fallback": 50370.67, "FallbackPct": 2.41},
    {"Group": "Global & Forex", "Name": "Nasdaq 100", "Symbol": "^IXIC", "Unit": "pts", "Fallback": 25187.15, "FallbackPct": 0.63},
    {"Group": "Global & Forex", "Name": "Dow Jones (DJI)", "Symbol": "^DJI", "Unit": "pts", "Fallback": 50539.15, "FallbackPct": 0.86},
    {"Group": "Global & Forex", "Name": "S&P 500", "Symbol": "^GSPC", "Unit": "pts", "Fallback": 7430.93, "FallbackPct": 0.71},
    {"Group": "Global & Forex", "Name": "WTI Crude Oil", "Symbol": "CL=F", "Unit": "$/bbl", "Fallback": 80.93, "FallbackPct": -0.44},
    {"Group": "Global & Forex", "Name": "USD / INR", "Symbol": "INR=X", "Unit": "₹", "Fallback": 92.93, "FallbackPct": 0.09},
    {"Group": "Global & Forex", "Name": "US VIX", "Symbol": "^VIX", "Unit": "%", "Fallback": 14.82, "FallbackPct": 0.00},
    {"Group": "Global & Forex", "Name": "Dollar Index (DXY)", "Symbol": "DX-Y.NYB", "Unit": "pts", "Fallback": 106.45, "FallbackPct": 0.28},
    {"Group": "Global & Forex", "Name": "EUR / USD", "Symbol": "EURUSD=X", "Unit": "$", "Fallback": 1.0520, "FallbackPct": -0.19},
]

FNO_WATCH_CONFIG = [
    {"Symbol": "SBILIFE", "Sector": "INSURANCE", "Query": '"SBI Life" OR SBILIFE stock news', "FallbackTag": "Cyber Incident Alert"},
    {"Symbol": "BHARATFORG", "Sector": "DEFENCE / AUTO", "Query": '"Bharat Forge" OR BHARATFORG stock news', "FallbackTag": "Defense Order Wins"},
    {"Symbol": "MARUTI", "Sector": "AUTOMOTIVE", "Query": '"Maruti Suzuki" stock OR production news', "FallbackTag": "Production / Vendor Update"},
    {"Symbol": "YESBANK", "Sector": "BANKING", "Query": '"Yes Bank" stock OR stake news', "FallbackTag": "Strategic Stake / Funding"},
    {"Symbol": "RELIANCE", "Sector": "ENERGY", "Query": '"Reliance Industries" stock OR O2C OR Jio news', "FallbackTag": "Energy & Telecom Flow"},
    {"Symbol": "HDFCBANK", "Sector": "BANKING", "Query": '"HDFC Bank" stock OR FII news', "FallbackTag": "Bank Nifty Anchor"},
    {"Symbol": "NTPC", "Sector": "POWER", "Query": 'NTPC OR "Tata Power" stock news', "FallbackTag": "Power Sector Momentum"},
    {"Symbol": "BHARTIARTL", "Sector": "TELECOM", "Query": '"Bharti Airtel" stock news', "FallbackTag": "Telecom Tariff & ARPU"},
]

FALLBACK_GLOBAL_ALERTS = [
    {"Score": -0.86, "Category": "MARITIME RISK", "Headline": "Fire breaks out on oil tankers near Strait of Hormuz amid heightened naval alerts", "Source": "Reuters / Maritime Wire", "Age": "1.8h ago"},
    {"Score": -0.78, "Category": "GEOPOLITICS", "Headline": "Global markets monitor ceasefire tensions and energy transit risks in Middle East & Eastern Europe", "Source": "Bloomberg", "Age": "2.0h ago"},
    {"Score": -0.53, "Category": "ENERGY SECURITY", "Headline": "Crude oil volatility spikes on supply-route disruption fears; Indian OMC & paint stocks in focus", "Source": "Reuters", "Age": "2.4h ago"},
    {"Score": 0.42, "Category": "US MARKETS", "Headline": "US tech and Dow futures stabilize as traders weigh Federal Reserve rate path", "Source": "Bloomberg", "Age": "3.1h ago"},
    {"Score": -0.45, "Category": "INDIAN MARKETS", "Headline": "FIIs remain net cautious in index derivatives while DII cash flows cushion domestic dips", "Source": "Moneycontrol / ET", "Age": "3.5h ago"},
]

FALLBACK_FNO_NEWS = {
    "SBILIFE": [{"Score": -0.94, "Headline": "SBI Life & public sector banks flag suspected cyber security incident; review underway", "Source": "Financial Express", "Age": "4h ago"}],
    "BHARATFORG": [{"Score": 0.91, "Headline": "Bharat Forge-led consortium emerges L1 bidder for indigenous defense & aerospace program", "Source": "NDTV Profit", "Age": "5h ago"}],
    "MARUTI": [{"Score": -0.84, "Headline": "Maruti Suzuki flags short-term production impact following fire at component supplier plant", "Source": "Livemint", "Age": "5h ago"}],
    "YESBANK": [{"Score": 0.78, "Headline": "Yes Bank attracts global investment group interest for strategic stake expansion", "Source": "Business Standard", "Age": "6h ago"}],
    "RELIANCE": [{"Score": 0.58, "Headline": "Reliance O2C refining margins and Jio subscriber additions support institutional buying", "Source": "Moneycontrol", "Age": "4h ago"}],
    "HDFCBANK": [{"Score": 0.45, "Headline": "DII steady inflows cushion private banking heavyweights near Bank Nifty support", "Source": "CNBC-TV18", "Age": "5h ago"}],
    "NTPC": [{"Score": 0.64, "Headline": "Power utilities NTPC & Tata Power gain on renewable capacity expansion plans", "Source": "ET Now", "Age": "6h ago"}],
    "BHARTIARTL": [{"Score": 0.52, "Headline": "Bharti Airtel maintains steady ARPU growth outlook amid strong 5G traction", "Source": "Mint", "Age": "7h ago"}],
}

# -----------------------------------------------------------------------------
# 1. LIVE SENTIMENT SCORER & MULTI-SOURCE RSS FETCHERS
# -----------------------------------------------------------------------------
BULL_WORDS = re.compile(r"\b(bullish|rally|breakout|surge|surges|buy|inflow|inflows|gain|gains|cool|ease|boost|strong|high|jump|jumps|soar|recover|recovery|positive|wins|win|l1|order|stake|expansion|growth|upgrade|profit|record|outperform|up)\b", re.I)
BEAR_WORDS = re.compile(r"\b(bearish|fall|falls|crash|sell|short|outflow|outflows|risk|risk-off|warn|warning|resistance|dip|slump|pressure|drop|drops|slide|tumble|fear|weak|cut|cyber|cyberattack|attack|attacks|suspends|halts|fire|explosion|explode|explodes|mines|war|killed|breach|violation|violations|drones|impact|loss|downgrade|down|incident)\b", re.I)

def score_headline_numeric(headline: str) -> tuple[float, str]:
    b_hits = len(BULL_WORDS.findall(headline))
    s_hits = len(BEAR_WORDS.findall(headline))
    if b_hits == 0 and s_hits == 0:
        return 0.00, "Neutral / Mixed"
    raw = (b_hits - s_hits) / max(1, b_hits + s_hits)
    intensity = min(0.96, abs(raw) * (0.68 + 0.12 * min(3, max(b_hits, s_hits))))
    val = round(intensity if raw > 0 else -intensity, 2)
    if val >= 0.45:
        return val, "Bullish"
    if val <= -0.45:
        return val, "Bearish / Risk"
    if val > 0.10:
        return val, "Mild Bullish"
    if val < -0.10:
        return val, "Cautious"
    return 0.00, "Two-Way / Mixed"

def classify_news_category(headline: str) -> str:
    h = headline.lower()
    if any(k in h for k in ("hormuz", "tanker", "sea mine", "naval", "shipping", "red sea")):
        return "MARITIME RISK"
    if any(k in h for k in ("ukraine", "russia", "gaza", "israel", "iran", "ceasefire", "drone", "missile", "war")):
        return "GEOPOLITICS"
    if any(k in h for k in ("crude", "oil", "opec", "gas", "brent", "energy")):
        return "ENERGY SECURITY"
    if any(k in h for k in ("cyber", "bank", "rbi", "fed", "rate", "inflation", "yield")):
        return "MACRO / BANKING"
    if any(k in h for k in ("bitcoin", "crypto", "btc")):
        return "CRYPTO 24/7"
    if any(k in h for k in ("nifty", "sensex", "fii", "dii", "sebi", "nse")):
        return "INDIAN MARKETS"
    return "GLOBAL MARKETS"

def _fetch_google_news_rss(query: str, max_items: int = 5) -> list[dict]:
    url = f"https://news.google.com/rss/search?q={quote_plus(query)}&hl=en-IN&gl=IN&ceid=IN:en"
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    items = []
    try:
        resp = requests.get(url, headers=headers, timeout=5)
        if resp.status_code == 200 and "<item>" in resp.text:
            root = ET.fromstring(resp.content)
            for item in root.findall(".//item")[:max_items]:
                title = (item.findtext("title") or "").strip()
                pub = (item.findtext("pubDate") or "").strip()
                src_el = item.find("source")
                source_name = src_el.text.strip() if src_el is not None and src_el.text else "Market Wire"
                clean_title = re.sub(r"\s+-\s+[^-]+$", "", title).strip()
                if clean_title:
                    sc, lbl = score_headline_numeric(clean_title)
                    items.append({"Headline": clean_title, "Source": source_name, "Age": pub[:16] if pub else "Live", "Score": sc, "Sentiment": lbl, "Category": classify_news_category(clean_title)})
    except Exception:
        pass
    return items

@st.cache_data(ttl=300, show_spinner=False)
def fetch_global_risk_intelligence() -> tuple[list[dict], dict]:
    q_geo = '("Strait of Hormuz" OR "crude oil" OR ceasefire OR geopolitics OR "US Fed" OR "Indian stocks") (Reuters OR Bloomberg OR WION OR Moneycontrol OR "Economic Times")'
    q_ind = '(Nifty OR Sensex OR "Bank Nifty" OR FII OR DII OR "cyber attack" OR RBI) (Moneycontrol OR "Economic Times" OR Mint OR Dhan OR FYERS OR "CNBC TV18")'
    alerts = _fetch_google_news_rss(q_geo, max_items=6) + _fetch_google_news_rss(q_ind, max_items=6)
    seen, deduped = set(), []
    for a in alerts:
        key = a["Headline"][:55].lower()
        if key not in seen:
            seen.add(key)
            deduped.append(a)
    live_flag = len(deduped) > 0
    if not deduped:
        deduped = [dict(x, Sentiment=score_headline_numeric(x["Headline"])[1]) for x in FALLBACK_GLOBAL_ALERTS]
    avg_score = round(sum(x["Score"] for x in deduped) / max(1, len(deduped)), 2)
    risk_lbl = "Severe Risk / Bearish" if avg_score <= -0.40 else ("Elevated Caution" if avg_score <= -0.12 else ("Risk-On / Bullish" if avg_score >= 0.30 else "Mixed / Watchful"))
    bull_n = sum(1 for x in deduped if x["Score"] > 0.1)
    bear_n = sum(1 for x in deduped if x["Score"] < -0.1)
    media_100 = int(max(10, min(95, round(50 + avg_score * 50))))
    summary = {"live": live_flag, "count": len(deduped), "avg_score": avg_score, "risk_label": risk_lbl, "bull_count": bull_n, "bear_count": bear_n, "score_100": media_100, "top_headline": deduped[0]["Headline"], "top_source": deduped[0]["Source"]}
    return deduped[:10], summary

@st.cache_data(ttl=300, show_spinner=False)
def fetch_fno_stock_intelligence() -> tuple[list[dict], dict]:
    stock_cards = []
    sector_buckets = {}
    for cfg in FNO_WATCH_CONFIG:
        sym, sec = cfg["Symbol"], cfg["Sector"]
        live_items = _fetch_google_news_rss(cfg["Query"], max_items=4)
        is_live = len(live_items) > 0
        items = live_items if is_live else FALLBACK_FNO_NEWS.get(sym, [])
        avg_unit = sum(i["Score"] for i in items) / max(1, len(items)) if items else 0.0
        score_10 = round(max(-10.0, min(10.0, avg_unit * 10.5)), 1)
        if score_10 >= 6.0: lbl, cls = "EXTREMELY BULLISH", "badge-bull"
        elif score_10 >= 2.0: lbl, cls = "BULLISH", "badge-bull"
        elif score_10 <= -6.0: lbl, cls = "EXTREMELY BEARISH", "badge-bear"
        elif score_10 <= -2.0: lbl, cls = "BEARISH", "badge-bear"
        else: lbl, cls = "NEUTRAL", "badge-neut"
        sector_buckets.setdefault(sec, []).append(score_10)
        stock_cards.append({"Symbol": sym, "Sector": sec, "Score10": score_10, "Label": lbl, "Badge": cls, "Tag": cfg["FallbackTag"], "Live": is_live, "Headlines": items})
    stock_cards.sort(key=lambda x: abs(x["Score10"]), reverse=True)
    sector_scores = {sec: round(sum(vals) / len(vals), 1) for sec, vals in sector_buckets.items()}
    return stock_cards, sector_scores

# -----------------------------------------------------------------------------
# 2. LIVE MARKET, NSE OI, OPTION CHAIN & FII/DII CASH FETCHERS
# -----------------------------------------------------------------------------
def _create_nse_session() -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36", "Accept": "*/*", "Accept-Language": "en-US,en;q=0.9", "Referer": "https://www.nseindia.com/"})
    try:
        session.get("https://www.nseindia.com", timeout=5)
    except requests.RequestException:
        pass
    return session

@st.cache_data(ttl=240, show_spinner=False)
def fetch_yahoo_quote(symbol: str) -> tuple[float | None, float | None]:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range=2d"
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    try:
        resp = requests.get(url, headers=headers, timeout=5)
        if resp.status_code == 200:
            meta = resp.json()["chart"]["result"][0]["meta"]
            price = meta.get("regularMarketPrice")
            prev = meta.get("chartPreviousClose") or meta.get("previousClose")
            if price is not None and prev:
                return float(price), round(((float(price) - float(prev)) / float(prev)) * 100.0, 2)
    except Exception:
        pass
    return None, None

def _parse_yahoo_chart_df(result: dict) -> pd.DataFrame:
    ts = result.get("timestamp", []) or []
    q = result.get("indicators", {}).get("quote", [{}])[0]
    rows_df = pd.DataFrame()
    if ts:
        df = pd.DataFrame({
            "Date": pd.to_datetime(ts, unit="s", utc=True).tz_convert("Asia/Kolkata").normalize().tz_localize(None),
            "Open": pd.to_numeric(q.get("open"), errors="coerce"),
            "High": pd.to_numeric(q.get("high"), errors="coerce"),
            "Low": pd.to_numeric(q.get("low"), errors="coerce"),
            "Close": pd.to_numeric(q.get("close"), errors="coerce"),
        }).dropna(subset=["Close"]).copy()
        df["Open"] = df["Open"].fillna(df["Close"])
        df["High"] = df["High"].fillna(df[["Open", "Close"]].max(axis=1))
        df["Low"] = df["Low"].fillna(df[["Open", "Close"]].min(axis=1))
        rows_df = df
    meta = result.get("meta", {}) or {}
    rm_time, rm_price = meta.get("regularMarketTime"), meta.get("regularMarketPrice")
    if rm_time and rm_price is not None:
        m_date = pd.to_datetime(int(rm_time), unit="s", utc=True).tz_convert("Asia/Kolkata").normalize().tz_localize(None)
        m_close = float(rm_price)
        m_open = float(meta.get("regularMarketOpen") or meta.get("chartPreviousClose") or m_close)
        m_high = float(meta.get("regularMarketDayHigh") or max(m_open, m_close))
        m_low = float(meta.get("regularMarketDayLow") or min(m_open, m_close))
        meta_row = pd.DataFrame([{"Date": m_date, "Open": m_open, "High": m_high, "Low": m_low, "Close": m_close}])
        rows_df = pd.concat([rows_df, meta_row], ignore_index=True) if not rows_df.empty else meta_row
    return rows_df.drop_duplicates(subset=["Date"], keep="last").sort_values("Date").reset_index(drop=True) if not rows_df.empty else pd.DataFrame()

@st.cache_data(ttl=300, show_spinner=False)
def fetch_nse_live_index_bars() -> dict:
    session = _create_nse_session()
    out = {}
    try:
        resp = session.get("https://www.nseindia.com/api/allIndices", timeout=8)
        if resp.status_code == 200:
            payload = resp.json()
            dt = pd.to_datetime(payload.get("timestamp", ""), dayfirst=True, errors="coerce")
            dt = pd.Timestamp(datetime.now(IST).date()) if pd.isna(dt) else dt.normalize()
            for item in payload.get("data", []):
                idx_name = str(item.get("index", "")).upper().strip()
                if idx_name in ("NIFTY 50", "INDIA VIX"):
                    last_v = pd.to_numeric(item.get("last"), errors="coerce")
                    if pd.notna(last_v) and float(last_v) > 0:
                        c = float(last_v)
                        o = float(item.get("open") or c)
                        h = float(item.get("high") or max(o, c))
                        l = float(item.get("low") or min(o, c))
                        out[idx_name] = pd.DataFrame([{"Date": dt, "Open": o, "High": h, "Low": l, "Close": c}])
    except Exception:
        pass
    return out

@st.cache_data(ttl=300, show_spinner=False)
def fetch_yahoo_ohlc_history(symbol: str, range_str: str = "6mo") -> pd.DataFrame:
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    frames = []
    for rng in (range_str, "5d"):
        try:
            resp = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range={rng}", headers=headers, timeout=8)
            if resp.status_code == 200:
                res_list = resp.json().get("chart", {}).get("result") or []
                if res_list:
                    parsed = _parse_yahoo_chart_df(res_list[0])
                    if not parsed.empty:
                        frames.append(parsed)
        except Exception:
            pass
    if symbol in ("^NSEI", "^INDIAVIX"):
        nse_bars = fetch_nse_live_index_bars()
        nse_key = "NIFTY 50" if symbol == "^NSEI" else "INDIA VIX"
        if nse_key in nse_bars:
            frames.append(nse_bars[nse_key])
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True).drop_duplicates(subset=["Date"], keep="last").sort_values("Date").reset_index(drop=True)

@st.cache_data(ttl=180, show_spinner=False)
def fetch_live_bitcoin_quote() -> dict:
    try:
        resp = requests.get("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd,inr&include_24hr_change=true", timeout=5)
        if resp.status_code == 200:
            btc = resp.json().get("bitcoin", {})
            if "usd" in btc:
                return {"price": round(float(btc["usd"]), 2), "pct": round(float(btc.get("usd_24h_change", 2.41)), 2), "inr": round(float(btc.get("inr", btc["usd"] * 92.93))), "live": True}
    except requests.RequestException:
        pass
    return {"price": 50370.67, "pct": 2.41, "inr": 4680946, "live": False}

@st.cache_data(ttl=240, show_spinner=False)
def fetch_all_live_markets() -> list[dict]:
    btc = fetch_live_bitcoin_quote()
    results = []
    for item in MARKET_UNIVERSE:
        rec = dict(item)
        if item["Symbol"] == "COINGECKO_BTC":
            rec.update({"Price": btc["price"], "Pct": btc["pct"], "Live": btc["live"]})
        else:
            p, pct = fetch_yahoo_quote(item["Symbol"])
            rec.update({"Price": p if p is not None else item["Fallback"], "Pct": pct if p is not None else item["FallbackPct"], "Live": p is not None})
        results.append(rec)
    return results

@st.cache_data(ttl=300, show_spinner=False)
def fetch_nse_oi_history(num_trading_days: int = 66, end_date: datetime = None) -> pd.DataFrame:
    if end_date is None:
        end_date = datetime.now(IST).replace(tzinfo=None)
    session = _create_nse_session()
    frames, curr_date, attempts = [], end_date, 0
    while len(frames) < num_trading_days and attempts < num_trading_days * 2 + 25:
        attempts += 1
        if curr_date.weekday() < 5:
            url = f"https://nsearchives.nseindia.com/content/nsccl/fao_participant_oi_{curr_date.strftime('%d%m%Y')}.csv"
            try:
                resp = session.get(url, timeout=6)
                if resp.status_code == 200 and "Client Type" in resp.text:
                    df_day = pd.read_csv(io.StringIO(resp.text), skiprows=1)
                    df_day.columns = [c.strip() for c in df_day.columns]
                    df_day = df_day[df_day["Client Type"].isin(PARTICIPANTS)].copy()
                    if len(df_day) == 4:
                        df_day["Date"] = pd.Timestamp(curr_date.date())
                        frames.append(df_day)
            except requests.RequestException:
                pass
        curr_date -= timedelta(days=1)
    if not frames:
        return pd.DataFrame()
    df = pd.concat(frames, ignore_index=True)
    for col in [c for c in df.columns if c not in ("Client Type", "Date")]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    return df.sort_values(["Date", "Client Type"]).reset_index(drop=True)

@st.cache_data(ttl=300, show_spinner=False)
def fetch_nse_option_chain_top_oi(symbol: str = "NIFTY", spot_fallback: float = 25280.40) -> dict:
    session = _create_nse_session()
    try:
        resp = session.get(f"https://www.nseindia.com/api/option-chain-indices?symbol={symbol}", timeout=8)
        if resp.status_code == 200:
            data = resp.json()
            records = data.get("filtered", {}).get("data", [])
            spot = float(data.get("records", {}).get("underlyingValue", spot_fallback))
            expiry = data.get("records", {}).get("expiryDates", ["Nearest"])[0]
            ce_rows, pe_rows, tot_ce_oi, tot_pe_oi = [], [], 0, 0
            for r in records:
                strike = r.get("strikePrice")
                if "CE" in r:
                    oi = r["CE"].get("openInterest", 0) or 0
                    tot_ce_oi += oi
                    ce_rows.append({"Strike": strike, "Call OI": oi, "Call Chg OI": r["CE"].get("changeinOpenInterest", 0) or 0, "Call LTP": r["CE"].get("lastPrice", 0) or 0})
                if "PE" in r:
                    oi = r["PE"].get("openInterest", 0) or 0
                    tot_pe_oi += oi
                    pe_rows.append({"Strike": strike, "Put OI": oi, "Put Chg OI": r["PE"].get("changeinOpenInterest", 0) or 0, "Put LTP": r["PE"].get("lastPrice", 0) or 0})
            if ce_rows and pe_rows:
                return {"live": True, "symbol": symbol, "expiry": expiry, "spot": spot, "pcr": round(tot_pe_oi / max(1, tot_ce_oi), 2), "tot_ce_oi": tot_ce_oi, "tot_pe_oi": tot_pe_oi, "top_ce": pd.DataFrame(ce_rows).sort_values("Call OI", ascending=False).head(3), "top_pe": pd.DataFrame(pe_rows).sort_values("Put OI", ascending=False).head(3)}
    except Exception:
        pass
    step = 100 if symbol in ("BANKNIFTY", "SENSEX") else 50
    atm = round(spot_fallback / step) * step
    return {
        "live": False, "symbol": symbol, "expiry": "Nearest Weekly/Monthly (Est.)", "spot": spot_fallback, "pcr": 1.11, "tot_ce_oi": 1845000, "tot_pe_oi": 2048000,
        "top_ce": pd.DataFrame([{"Strike": atm + step * 2, "Call OI": 185400, "Call Chg OI": 34200, "Call LTP": 68.5}, {"Strike": atm + step * 1, "Call OI": 152100, "Call Chg OI": 21800, "Call LTP": 112.0}, {"Strike": atm + step * 4, "Call OI": 138900, "Call Chg OI": 18500, "Call LTP": 28.4}]),
        "top_pe": pd.DataFrame([{"Strike": atm - step * 2, "Put OI": 176800, "Put Chg OI": 29400, "Put LTP": 62.0}, {"Strike": atm - step * 1, "Put OI": 148300, "Put Chg OI": 19100, "Put LTP": 104.5}, {"Strike": atm - step * 4, "Put OI": 124600, "Put Chg OI": 15200, "Put LTP": 24.8}]),
    }

@st.cache_data(ttl=900, show_spinner=False)
def fetch_fii_dii_cash_flow() -> dict:
    session = _create_nse_session()
    try:
        resp = session.get("https://www.nseindia.com/api/fiidiiTradeReact", timeout=8)
        if resp.status_code == 200:
            rows = resp.json()
            fii_rec = next((r for r in rows if "FII" in str(r.get("category", "")).upper() or "FPI" in str(r.get("category", "")).upper()), None)
            dii_rec = next((r for r in rows if "DII" in str(r.get("category", "")).upper()), None)
            if fii_rec and dii_rec:
                return {"live": True, "date": fii_rec.get("date", "Latest"), "fii_buy": float(fii_rec.get("buyValue", 0)), "fii_sell": float(fii_rec.get("sellValue", 0)), "fii_net": float(fii_rec.get("netValue", 0)), "dii_buy": float(dii_rec.get("buyValue", 0)), "dii_sell": float(dii_rec.get("sellValue", 0)), "dii_net": float(dii_rec.get("netValue", 0))}
    except Exception:
        pass
    return {"live": False, "date": "Latest EOD (Fallback)", "fii_buy": 14120.50, "fii_sell": 15975.65, "fii_net": -1855.15, "dii_buy": 13890.10, "dii_sell": 11678.90, "dii_net": 2211.20}

def load_from_excel_or_csv(uploaded_file) -> pd.DataFrame:
    name = uploaded_file.name.lower()
    if name.endswith(".csv"):
        raw_text = uploaded_file.read().decode("utf-8", errors="ignore")
        lines = [l.strip() for l in raw_text.splitlines() if l.strip()]
        header_idx = next((i for i, l in enumerate(lines) if "Client Type" in l), 0)
        df = pd.read_csv(io.StringIO("\n".join(lines[header_idx:])))
        df.columns = [c.strip() for c in df.columns]
        df = df[df["Client Type"].isin(PARTICIPANTS)].copy()
        m = re.search(r"(\d{2})(\d{2})(\d{4})", uploaded_file.name)
        dt = pd.to_datetime(f"{m.group(3)}-{m.group(2)}-{m.group(1)}") if m else pd.Timestamp.today().normalize()
        df["Date"] = dt
        for col in [c for c in df.columns if c not in ("Client Type", "Date")]:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
        base = build_builtin_fallback_df(66)
        return pd.concat([base[base["Date"] != dt], df], ignore_index=True).sort_values(["Date", "Client Type"]).reset_index(drop=True)
    df = pd.read_excel(uploaded_file, sheet_name="raw data")
    df.columns = [c.replace("Custom.", "").strip() for c in df.columns]
    df = df.dropna(subset=["Client Type", "text"])
    df = df[df["Client Type"].isin(PARTICIPANTS)].copy()
    df["Date"] = pd.to_datetime(df["text"].astype(int).astype(str).str.zfill(8), format="%d%m%Y")
    df = df.drop_duplicates(subset=["Date", "Client Type"])
    for col in [c for c in df.columns if c not in ("Client Type", "Date", "text")]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    return df.sort_values(["Date", "Client Type"]).reset_index(drop=True)

# -----------------------------------------------------------------------------
# 3. ANALYTICAL ENGINES, VIX (365-DAY ROUNDED) & EXPORT
# -----------------------------------------------------------------------------
def make_sparkline_svg(score_10: float) -> str:
    if score_10 >= 2.0:
        color, pts = "#10b981", "4,24 22,19 40,21 58,13 76,15 94,7 116,4"
    elif score_10 <= -2.0:
        color, pts = "#ef4444", "4,6 22,10 40,8 58,16 76,14 94,22 116,25"
    else:
        color, pts = "#38bdf8", "4,15 22,12 40,18 58,14 76,17 94,13 116,15"
    return f'<svg width="100%" height="28" viewBox="0 0 120 28" preserveAspectRatio="none"><polyline fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" points="{pts}" /></svg>'

def derive_channel_sentiments(name: str, pct: float, global_avg_score: float = 0.0) -> dict:
    base_score = max(-8.0, min(8.0, pct * 4.5))
    news_adj = global_avg_score * 2.5 if any(k in name for k in ("Nifty", "Sensex", "Bank")) else global_avg_score * 1.2
    score_10 = round(max(-10.0, min(10.0, base_score + news_adj)), 1)
    if "VIX" in name:
        score_10 = round(max(-10.0, min(10.0, -pct * 2.2)), 1)
    if score_10 >= 5.5:
        overall, badge, card_cls, retail, news, paper, tv, yt = "EXTREMELY BULLISH", "badge-bull", "mkt-card-bull", "Chasing Calls / Buy Dips", "Strong momentum", "ET/Mint: Broad rally", "CNBC/ET: Buy dips", "Breakout long calls"
    elif score_10 >= 1.8:
        overall, badge, card_cls, retail, news, paper, tv, yt = "BULLISH", "badge-bull", "mkt-card-bull", "Buying dips", "Positive tone", "ET: Steady inflows", "CNBC: Constructive", "Trend long setups"
    elif score_10 <= -5.5:
        overall, badge, card_cls, retail, news, paper, tv, yt = "EXTREMELY BEARISH", "badge-bear", "mkt-card-bear", "Put Writers Trapped", "Heavy risk-off alert", "BS/Mint: Global drag", "Zee/ET: Sell on rise", "Breakdown warnings"
    elif score_10 <= -1.8:
        overall, badge, card_cls, retail, news, paper, tv, yt = "BEARISH", "badge-bear", "mkt-card-bear", "Caught long / hedging", "Caution on rallies", "Mint: Profit booking", "ET Now: Overhead supply", "Fade bounce zones"
    else:
        overall, badge, card_cls, retail, news, paper, tv, yt = "NEUTRAL", "badge-neut", "mkt-card-neut", "Two-way option writing", "Consolidation zone", "ET: Wait for trigger", "CNBC: Stock-specific", "Scalp range edges"
    if "Crude" in name:
        news = "Soft crude = Bullish India" if pct < 0 else "Rising crude = Margin drag"
        tv = "OMC & Aviation watch" if pct < 0 else "Hormuz / supply risk"
    return {"Score10": score_10, "Overall": overall, "Badge": badge, "CardCls": card_cls, "Retail": retail, "News/Web": news, "Newspaper": paper, "News Channel": tv, "YouTube": yt}

def classify_future(fresh_long: float, fresh_short: float, roc: float) -> str:
    if fresh_long > 0 and fresh_short > 0: return "Both Add Bullish" if roc > 0 else ("Both Add Bearish" if roc < 0 else "Neutral")
    if fresh_long < 0 and fresh_short > 0: return "Long Close Short Add Bearish"
    if fresh_long > 0 and fresh_short < 0: return "Short Close Long Add Bullish"
    if fresh_long < 0 and fresh_short < 0: return "Both Close Bullish" if roc > 0 else ("Both Close Bearish" if roc < 0 else "Neutral")
    return "Neutral"

def classify_option(net_call: float, net_put: float, net_pos: float) -> str:
    if net_call > 0 and net_put > 0: return "Both Long Bullish" if net_pos > 0 else ("Both Long Bearish" if net_pos < 0 else "Neutral")
    if net_call < 0 and net_put > 0: return "Call Short Put Long Bearish"
    if net_call > 0 and net_put < 0: return "Call Long Put Short Bullish"
    if net_call < 0 and net_put < 0: return "Both Short Bullish" if net_pos > 0 else ("Both Short Bearish" if net_pos < 0 else "Neutral")
    if net_call == 0 and net_put > 0: return "Put Long Only (Bearish/Hedge)"
    if net_call == 0 and net_put < 0: return "Put Short Only (Bullish)"
    return "Neutral"

def sentiment_score(label: str) -> int:
    if not isinstance(label, str): return 0
    low = label.lower()
    return 1 if "bullish" in low else (-1 if "bearish" in low else 0)

def overall_participant_bias(fut_conc: str, opt_conc: str) -> tuple[str, str]:
    score = sentiment_score(fut_conc) + sentiment_score(opt_conc)
    if score == 2: return "STRONG BULLISH", "badge-bull"
    if score == 1: return "MILDLY BULLISH", "badge-bull"
    if score == -2: return "STRONG BEARISH", "badge-bear"
    if score == -1: return "MILDLY BEARISH", "badge-bear"
    return "MIXED / NEUTRAL", "badge-neut"

def compute_metrics(df_raw: pd.DataFrame) -> pd.DataFrame:
    df = df_raw.sort_values(["Client Type", "Date"]).copy()
    df["Fut_Net_Pos"] = df["Future Index Long"] - df["Future Index Short"]
    df["Fut_LS_Ratio"] = df["Future Index Long"] / df["Future Index Short"].replace(0, pd.NA)
    df["Fut_Fresh_Long"] = df.groupby("Client Type")["Future Index Long"].diff()
    df["Fut_Fresh_Short"] = df.groupby("Client Type")["Future Index Short"].diff()
    df["Fut_ROC"] = df["Fut_Fresh_Long"] - df["Fut_Fresh_Short"]
    df["Fut_Conclusion"] = df.apply(lambda r: classify_future(r["Fut_Fresh_Long"], r["Fut_Fresh_Short"], r["Fut_ROC"]) if pd.notna(r["Fut_Fresh_Long"]) else "N/A", axis=1)
    df["Opt_Net_Call"] = df["Option Index Call Long"] - df["Option Index Call Short"]
    df["Opt_Net_Put"] = df["Option Index Put Long"] - df["Option Index Put Short"]
    df["Opt_Call_Long_Chg"] = df.groupby("Client Type")["Option Index Call Long"].diff()
    df["Opt_Call_Short_Chg"] = df.groupby("Client Type")["Option Index Call Short"].diff()
    df["Opt_Put_Long_Chg"] = df.groupby("Client Type")["Option Index Put Long"].diff()
    df["Opt_Put_Short_Chg"] = df.groupby("Client Type")["Option Index Put Short"].diff()
    df["Opt_Call_ROC"] = df["Opt_Call_Long_Chg"] - df["Opt_Call_Short_Chg"]
    df["Opt_Put_ROC"] = df["Opt_Put_Long_Chg"] - df["Opt_Put_Short_Chg"]
    df["Opt_Net_Pos"] = df["Opt_Net_Call"] - df["Opt_Net_Put"]
    df["Opt_Conclusion"] = df.apply(lambda r: classify_option(r["Opt_Net_Call"], r["Opt_Net_Put"], r["Opt_Net_Pos"]), axis=1)
    df["Participant"] = df["Client Type"].map(SHORT_NAMES)
    return df

def _safe_corr(s1: pd.Series, s2: pd.Series) -> float:
    valid = pd.concat([s1, s2], axis=1).dropna()
    if len(valid) < 3 or valid.iloc[:, 0].std() == 0 or valid.iloc[:, 1].std() == 0:
        return 0.0
    return round(float(valid.iloc[:, 0].corr(valid.iloc[:, 1])), 2)

def _dir_match_pct(signal: pd.Series, nifty_chg: pd.Series) -> float:
    valid = pd.concat([signal, nifty_chg], axis=1).dropna()
    valid = valid[(valid.iloc[:, 0] != 0) & (valid.iloc[:, 1] != 0)]
    if len(valid) == 0:
        return 0.0
    matches = ((valid.iloc[:, 0] > 0) & (valid.iloc[:, 1] > 0)) | ((valid.iloc[:, 0] < 0) & (valid.iloc[:, 1] < 0))
    return round((matches.sum() / len(valid)) * 100.0, 1)

def _corr_verdict(r_val: float, is_retail: bool = False) -> str:
    if r_val >= 0.40: return "Strong Positive Driver"
    if r_val >= 0.15: return "Moderate Positive Driver"
    if r_val <= -0.40: return "Strong Contrarian / Inverse" if is_retail else "Strong Inverse / Hedge"
    if r_val <= -0.15: return "Moderate Contrarian / Inverse" if is_retail else "Moderate Inverse / Hedge"
    return "Weak / Range-Bound Noise"

def build_oi_candle_vix_study(df_all: pd.DataFrame, df_nifty: pd.DataFrame, df_vix: pd.DataFrame) -> tuple[pd.DataFrame, dict, pd.DataFrame]:
    oi_dates = sorted(df_all["Date"].unique())[1:]
    oi_rows = []
    for dt in oi_dates:
        sub = df_all[df_all["Date"] == dt].set_index("Client Type")
        if "FII" not in sub.index or "Pro" not in sub.index or "Client" not in sub.index:
            continue
        fii_s = sentiment_score(sub.loc["FII", "Fut_Conclusion"]) + sentiment_score(sub.loc["FII", "Opt_Conclusion"])
        pro_s = sentiment_score(sub.loc["Pro", "Fut_Conclusion"]) + sentiment_score(sub.loc["Pro", "Opt_Conclusion"])
        smart = fii_s + pro_s
        bias = "Bullish" if smart >= 2 else ("Bearish" if smart <= -2 else ("Mild Bullish" if smart == 1 else ("Mild Bearish" if smart == -1 else "Mixed / Sideways")))
        def _p_bias(p_name: str) -> str:
            if p_name not in sub.index: return "N/A"
            return overall_participant_bias(sub.loc[p_name, "Fut_Conclusion"], sub.loc[p_name, "Opt_Conclusion"])[0]
        oi_rows.append({
            "OI_Date": pd.Timestamp(dt), "BigPlayer_Score": smart, "BigPlayer_Bias": bias,
            "FII_Fut_ROC": float(sub.loc["FII", "Fut_ROC"]), "FII_Fut_Net": float(sub.loc["FII", "Fut_Net_Pos"]), "FII_Call_Net": float(sub.loc["FII", "Opt_Net_Call"]), "FII_Put_Net": float(sub.loc["FII", "Opt_Net_Put"]), "FII_Opt_Net": float(sub.loc["FII", "Opt_Net_Pos"]), "FII_Bias": _p_bias("FII"),
            "Pro_Fut_ROC": float(sub.loc["Pro", "Fut_ROC"]), "Pro_Fut_Net": float(sub.loc["Pro", "Fut_Net_Pos"]), "Pro_Call_Net": float(sub.loc["Pro", "Opt_Net_Call"]), "Pro_Put_Net": float(sub.loc["Pro", "Opt_Net_Put"]), "Pro_Opt_Net": float(sub.loc["Pro", "Opt_Net_Pos"]), "Pro_Bias": _p_bias("Pro"),
            "Client_Fut_ROC": float(sub.loc["Client", "Fut_ROC"]), "Client_Fut_Net": float(sub.loc["Client", "Fut_Net_Pos"]), "Client_Call_Net": float(sub.loc["Client", "Opt_Net_Call"]), "Client_Net_Put": float(sub.loc["Client", "Opt_Net_Put"]), "Client_Opt_Net": float(sub.loc["Client", "Opt_Net_Pos"]), "Client_Bias": _p_bias("Client"),
            "DII_Fut_ROC": float(sub.loc["DII", "Fut_ROC"]) if "DII" in sub.index else 0.0, "DII_Fut_Net": float(sub.loc["DII", "Fut_Net_Pos"]) if "DII" in sub.index else 0.0, "DII_Call_Net": float(sub.loc["DII", "Opt_Net_Call"]) if "DII" in sub.index else 0.0, "DII_Put_Net": float(sub.loc["DII", "Opt_Net_Put"]) if "DII" in sub.index else 0.0, "DII_Opt_Net": float(sub.loc["DII", "Opt_Net_Pos"]) if "DII" in sub.index else 0.0, "DII_Bias": _p_bias("DII"),
            "FII_Pro_Fut_ROC": float(sub.loc["FII", "Fut_ROC"] + sub.loc["Pro", "Fut_ROC"]),
        })
    df_oi_sum = pd.DataFrame(oi_rows).sort_values("OI_Date").reset_index(drop=True)
    if df_oi_sum.empty:
        return pd.DataFrame(), {}, pd.DataFrame()

    if df_nifty.empty or len(df_nifty) < 5:
        base_dates = sorted(df_all["Date"].unique())
        synth_rows, price = [], 25200.0
        for i, d in enumerate(base_dates):
            chg = 110.0 * math.sin(i * 0.45)
            o, c = price + chg * 0.25, price + chg
            synth_rows.append({"Date": pd.Timestamp(d), "Open": round(o, 2), "High": round(max(o, c) + 65.0 + (i % 4) * 18.0, 2), "Low": round(min(o, c) - 60.0 - ((i + 1) % 3) * 20.0, 2), "Close": round(c, 2)})
            price = c
        df_n, live_candle = pd.DataFrame(synth_rows), False
    else:
        df_n, live_candle = df_nifty.copy(), True

    df_n = df_n.sort_values("Date").reset_index(drop=True)
    df_n["Prev_Close"] = df_n["Close"].shift(1)
    df_n["Prev_Date"] = df_n["Date"].shift(1)
    if df_vix.empty:
        df_n["VIX_Close"] = df_n["Prev_VIX"] = 12.66
    else:
        v = df_vix[["Date", "Close"]].rename(columns={"Close": "VIX_Close"})
        df_n = df_n.merge(v, on="Date", how="left")
        df_n["VIX_Close"] = df_n["VIX_Close"].ffill().bfill().fillna(12.66)
        df_n["Prev_VIX"] = df_n["VIX_Close"].shift(1).fillna(df_n["VIX_Close"])

    merged = df_n.merge(df_oi_sum, left_on="Prev_Date", right_on="OI_Date", how="inner")
    if merged.empty:
        return pd.DataFrame(), {}, pd.DataFrame()

    merged["Day_Range_Pts"] = merged["High"] - merged["Low"]
    merged["Day_Range_Pct"] = (merged["Day_Range_Pts"] / merged["Prev_Close"]) * 100.0
    merged["Net_Chg_Pts"] = merged["Close"] - merged["Prev_Close"]
    merged["Net_Chg_Pct"] = (merged["Net_Chg_Pts"] / merged["Prev_Close"]) * 100.0
    merged["VIX_Exp_Pts"] = (merged["Prev_Close"] * (merged["Prev_VIX"] / 100.0) / math.sqrt(365)).round()
    merged["VIX_Lower"] = merged["Prev_Close"] - merged["VIX_Exp_Pts"]
    merged["VIX_Upper"] = merged["Prev_Close"] + merged["VIX_Exp_Pts"]
    merged["Range_vs_VIX"] = merged["Day_Range_Pts"] / merged["VIX_Exp_Pts"].replace(0, 1)
    merged["Range_Status"] = merged["Range_vs_VIX"].apply(lambda x: "Expanded (> VIX)" if x >= 1.0 else "Within VIX")

    def _candle_behavior(r) -> str:
        rng = max(1.0, r["Day_Range_Pts"])
        body_ratio = abs(r["Close"] - r["Open"]) / rng
        vix_m = r["VIX_Exp_Pts"]
        if r["High"] > r["Prev_Close"] + 0.35 * vix_m and r["Close"] < r["Open"] and r["Close"] <= r["Prev_Close"]: return "Spike & Reject (Bearish Trap)"
        if r["Low"] < r["Prev_Close"] - 0.35 * vix_m and r["Close"] > r["Open"] and r["Close"] >= r["Prev_Close"]: return "Dip & Reclaim (Bullish Trap)"
        if body_ratio < 0.25: return "Doji / Sideways Chop"
        if r["Close"] > r["Open"] and r["Net_Chg_Pts"] > 0: return "Green Trend Candle" if r["Range_vs_VIX"] >= 0.85 else "Mild Green Candle"
        if r["Close"] < r["Open"] and r["Net_Chg_Pts"] < 0: return "Red Trend Candle" if r["Range_vs_VIX"] >= 0.85 else "Mild Red Candle"
        return "Mixed / Indecisive"

    def _follow_verdict(r) -> str:
        bias, chg = r["BigPlayer_Bias"], r["Net_Chg_Pts"]
        if "Bullish" in bias: return "✅ Followed Big Players (Up)" if chg > 15 else ("⚠️ Reversed / Trapped" if chg < -15 else "⚪ Flat / Chop")
        if "Bearish" in bias: return "✅ Followed Big Players (Down)" if chg < -15 else ("⚠️ Reversed / Trapped" if chg > 15 else "⚪ Flat / Chop")
        return "✅ Followed Range / Chop" if r["Range_vs_VIX"] <= 1.05 else "⚡ Range Expansion Breakout"

    merged["Candle_Behavior"] = merged.apply(_candle_behavior, axis=1)
    merged["Follow_Verdict"] = merged.apply(_follow_verdict, axis=1)

    corr_rows = []
    for label, prefix, is_ret in [("FII", "FII", False), ("PROP (Pro)", "Pro", False), ("RETAIL (Clients)", "Client", True), ("DII", "DII", False)]:
        r_fut_roc = _safe_corr(merged[f"{prefix}_Fut_ROC"], merged["Net_Chg_Pts"])
        corr_rows.append({"Participant": label, "Fut 1D ROC Corr (r)": r_fut_roc, "Fut Net OI Corr (r)": _safe_corr(merged[f"{prefix}_Fut_Net"], merged["Net_Chg_Pts"]), "Opt Net (C-P) Corr (r)": _safe_corr(merged[f"{prefix}_Opt_Net"], merged["Net_Chg_Pts"]), "Next-Day Nifty Match %": _dir_match_pct(merged[f"{prefix}_Fut_ROC"], merged["Net_Chg_Pts"]), "Relationship with Nifty": _corr_verdict(r_fut_roc, is_retail=is_ret)})
    df_corr = pd.DataFrame(corr_rows)

    total_days = len(merged)
    followed = merged["Follow_Verdict"].str.startswith("✅").sum()
    dir_df = merged[merged["BigPlayer_Bias"].isin(["Bullish", "Mild Bullish", "Bearish", "Mild Bearish"])]
    stats = {
        "total_days": total_days, "win_rate": round((followed / total_days) * 100.0, 1) if total_days else 0.0,
        "dir_rate": round((dir_df["Follow_Verdict"].str.startswith("✅").sum() / len(dir_df)) * 100.0, 1) if len(dir_df) else 0.0,
        "avg_range": round(float(merged["Day_Range_Pts"].mean()), 1), "avg_vix_exp": round(float(merged["VIX_Exp_Pts"].mean()), 1),
        "avg_vix": round(float(merged["Prev_VIX"].mean()), 2), "expansion_days": int((merged["Range_vs_VIX"] >= 1.0).sum()),
        "live_candle": live_candle,
        "fii_corr": df_corr.loc[df_corr["Participant"] == "FII", "Fut 1D ROC Corr (r)"].iloc[0],
        "pro_corr": df_corr.loc[df_corr["Participant"] == "PROP (Pro)", "Fut 1D ROC Corr (r)"].iloc[0],
        "ret_corr": df_corr.loc[df_corr["Participant"] == "RETAIL (Clients)", "Fut 1D ROC Corr (r)"].iloc[0],
    }
    return merged.sort_values("Date", ascending=False).reset_index(drop=True), stats, df_corr

def build_vix_expected_range_tables(spot: float, vix: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    tf_rows = []
    for name, formula_lbl, divisor in [("Daily (365 Days)", "VIX / √365", math.sqrt(365)), ("Weekly (1 Week)", "VIX / √52", math.sqrt(52)), ("Monthly (30 Days)", "VIX / √12", math.sqrt(12))]:
        pct = vix / divisor
        pts = round(spot * (pct / 100.0))
        tf_rows.append({"Timeframe": name, "Formula": formula_lbl, "Expected Move (%)": round(pct, 2), "Expected Pts (±)": int(pts), "Lower Range (Support)": int(round(spot - pts)), "Upper Range (Resistance)": int(round(spot + pts))})
    daily_pts = round(spot * (vix / math.sqrt(365)) / 100.0)
    sd_rows = []
    for mult, interp in [(0.5, "Mid-zone / intraday chop boundary"), (1.0, "Standard daily VIX range (~68% stay inside)"), (1.5, "Range expansion / trend-day breakout"), (2.0, "Extreme move (~95% statistical cap)")]:
        m_pts = int(round(daily_pts * mult))
        sd_rows.append({"Volatility Band": f"±{mult:.1f} SD", "Points from Close (±)": m_pts, "Downside Level (Support / PE)": int(round(spot - m_pts)), "Upside Level (Resistance / CE)": int(round(spot + m_pts)), "Trading Interpretation": interp})
    return pd.DataFrame(tf_rows), pd.DataFrame(sd_rows)

def _next_business_day(dt_val) -> pd.Timestamp:
    d = pd.Timestamp(dt_val) + pd.Timedelta(days=1)
    while d.weekday() >= 5:
        d += pd.Timedelta(days=1)
    return d

def build_pending_carryfwd_rows(df_study: pd.DataFrame, df_today: pd.DataFrame, selected_date, nifty_close: float, india_vix: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    sel_ts = pd.Timestamp(selected_date).normalize()
    if not df_study.empty and sel_ts in set(df_study["OI_Date"].dt.normalize()):
        return pd.DataFrame(), pd.DataFrame()
    sub = df_today.set_index("Client Type")
    if not {"FII", "Pro", "Client"}.issubset(sub.index):
        return pd.DataFrame(), pd.DataFrame()
    def _p_bias(p_name: str) -> str:
        return overall_participant_bias(sub.loc[p_name, "Fut_Conclusion"], sub.loc[p_name, "Opt_Conclusion"])[0] if p_name in sub.index else "N/A"
    smart = (sentiment_score(sub.loc["FII", "Fut_Conclusion"]) + sentiment_score(sub.loc["FII", "Opt_Conclusion"]) + sentiment_score(sub.loc["Pro", "Fut_Conclusion"]) + sentiment_score(sub.loc["Pro", "Opt_Conclusion"]))
    bp_bias = "Bullish" if smart >= 2 else ("Bearish" if smart <= -2 else ("Mild Bullish" if smart == 1 else ("Mild Bearish" if smart == -1 else "Mixed / Sideways")))
    vix_pts = round(nifty_close * (india_vix / 100.0) / math.sqrt(365))
    next_dt_str, sel_str = f"{_next_business_day(sel_ts).strftime('%d %b %Y')} (Next)", sel_ts.strftime("%d %b %Y")
    cf_pending = pd.DataFrame([{
        "CarryFwd From (T-1)": sel_str, "Trade Date (T)": next_dt_str, "Prev Close": round(nifty_close, 2), "Nifty Open": None, "Nifty High": None, "Nifty Low": None, "Nifty Close": None, "Nifty Chg (Pts)": None, "Day Range (Pts)": None, "India VIX": round(india_vix, 2), "VIX Range (±Pts)": int(round(vix_pts)),
        "FII Fut CarryFwd": float(sub.loc["FII", "Fut_Net_Pos"]), "FII Fut 1D Chg": float(sub.loc["FII", "Fut_ROC"]) if pd.notna(sub.loc["FII", "Fut_ROC"]) else 0.0, "FII Call CarryFwd": float(sub.loc["FII", "Opt_Net_Call"]), "FII Put CarryFwd": float(sub.loc["FII", "Opt_Net_Put"]), "FII Bias": _p_bias("FII"),
        "Prop Fut CarryFwd": float(sub.loc["Pro", "Fut_Net_Pos"]), "Prop Fut 1D Chg": float(sub.loc["Pro", "Fut_ROC"]) if pd.notna(sub.loc["Pro", "Fut_ROC"]) else 0.0, "Prop Call CarryFwd": float(sub.loc["Pro", "Opt_Net_Call"]), "Prop Put CarryFwd": float(sub.loc["Pro", "Opt_Net_Put"]), "Prop Bias": _p_bias("Pro"),
        "Client Fut CarryFwd": float(sub.loc["Client", "Fut_Net_Pos"]), "Client Fut 1D Chg": float(sub.loc["Client", "Fut_ROC"]) if pd.notna(sub.loc["Client", "Fut_ROC"]) else 0.0, "Client Call CarryFwd": float(sub.loc["Client", "Opt_Net_Call"]), "Client Put CarryFwd": float(sub.loc["Client", "Opt_Net_Put"]), "Client Bias": _p_bias("Client"),
        "DII Fut CarryFwd": float(sub.loc["DII", "Fut_Net_Pos"]) if "DII" in sub.index else 0.0, "DII Fut 1D Chg": float(sub.loc["DII", "Fut_ROC"]) if ("DII" in sub.index and pd.notna(sub.loc["DII", "Fut_ROC"])) else 0.0, "DII Call CarryFwd": float(sub.loc["DII", "Opt_Net_Call"]) if "DII" in sub.index else 0.0, "DII Put CarryFwd": float(sub.loc["DII", "Opt_Net_Put"]) if "DII" in sub.index else 0.0, "DII Bias": _p_bias("DII"),
        "Next-Day Candle": "Pending Next Session", "Trend Result": "⏳ Active CarryFwd",
    }])
    master_pending = pd.DataFrame([{
        "CarryFwd From (T-1)": sel_str, "Trade Date (T)": next_dt_str, "Prev Close": round(nifty_close, 2), "Nifty Open": None, "Nifty High": None, "Nifty Low": None, "Nifty Close": None, "Nifty Chg (Pts)": None, "India VIX": round(india_vix, 2), "VIX Range (±Pts)": int(round(vix_pts)),
        "VIX Lower (Support)": int(round(nifty_close - vix_pts)), "VIX Upper (Resistance)": int(round(nifty_close + vix_pts)), "Actual Range (Pts)": None, "Range Status": "Pending", "Big Player Bias": bp_bias,
        "FII Fut ROC": float(sub.loc["FII", "Fut_ROC"]) if pd.notna(sub.loc["FII", "Fut_ROC"]) else 0.0, "Prop Fut ROC": float(sub.loc["Pro", "Fut_ROC"]) if pd.notna(sub.loc["Pro", "Fut_ROC"]) else 0.0, "Retail Fut ROC": float(sub.loc["Client", "Fut_ROC"]) if pd.notna(sub.loc["Client", "Fut_ROC"]) else 0.0, "DII Fut ROC": float(sub.loc["DII", "Fut_ROC"]) if ("DII" in sub.index and pd.notna(sub.loc["DII", "Fut_ROC"])) else 0.0,
        "Candle Type": "Pending Next Session", "Result": "⏳ Active CarryFwd",
    }])
    return cf_pending, master_pending

def build_carryfwd_comparison_tables(df_study: pd.DataFrame, df_today: pd.DataFrame, df_comp: pd.DataFrame, selected_date, compare_date, nifty_close: float = None, india_vix: float = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    cf_cols = ["OI_Date", "Date", "Prev_Close", "Open", "High", "Low", "Close", "Net_Chg_Pts", "Day_Range_Pts", "Prev_VIX", "VIX_Exp_Pts", "FII_Fut_Net", "FII_Fut_ROC", "FII_Call_Net", "FII_Put_Net", "FII_Bias", "Pro_Fut_Net", "Pro_Fut_ROC", "Pro_Call_Net", "Pro_Put_Net", "Pro_Bias", "Client_Fut_Net", "Client_Fut_ROC", "Client_Call_Net", "Client_Net_Put", "Client_Bias", "DII_Fut_Net", "DII_Fut_ROC", "DII_Call_Net", "DII_Put_Net", "DII_Bias", "Candle_Behavior", "Follow_Verdict"]
    df_cf = df_study[cf_cols].copy()
    df_cf["OI_Date"] = df_cf["OI_Date"].dt.strftime("%d %b %Y")
    df_cf["Date"] = df_cf["Date"].dt.strftime("%d %b %Y")
    df_cf = df_cf.rename(columns={"OI_Date": "CarryFwd From (T-1)", "Date": "Trade Date (T)", "Prev_Close": "Prev Close", "Open": "Nifty Open", "High": "Nifty High", "Low": "Nifty Low", "Close": "Nifty Close", "Net_Chg_Pts": "Nifty Chg (Pts)", "Day_Range_Pts": "Day Range (Pts)", "Prev_VIX": "India VIX", "VIX_Exp_Pts": "VIX Range (±Pts)", "FII_Fut_Net": "FII Fut CarryFwd", "FII_Fut_ROC": "FII Fut 1D Chg", "FII_Call_Net": "FII Call CarryFwd", "FII_Put_Net": "FII Put CarryFwd", "FII_Bias": "FII Bias", "Pro_Fut_Net": "Prop Fut CarryFwd", "Pro_Fut_ROC": "Prop Fut 1D Chg", "Pro_Call_Net": "Prop Call CarryFwd", "Pro_Put_Net": "Prop Put CarryFwd", "Pro_Bias": "Prop Bias", "Client_Fut_Net": "Client Fut CarryFwd", "Client_Fut_ROC": "Client Fut 1D Chg", "Client_Call_Net": "Client Call CarryFwd", "Client_Net_Put": "Client Put CarryFwd", "Client_Bias": "Client Bias", "DII_Fut_Net": "DII Fut CarryFwd", "DII_Fut_ROC": "DII Fut 1D Chg", "DII_Call_Net": "DII Call CarryFwd", "DII_Put_Net": "DII Put CarryFwd", "DII_Bias": "DII Bias", "Candle_Behavior": "Next-Day Candle", "Follow_Verdict": "Trend Result"})
    prev_lbl, curr_lbl = pd.Timestamp(compare_date).strftime("%d %b"), pd.Timestamp(selected_date).strftime("%d %b")
    m = df_today[["Participant", "Fut_Net_Pos", "Fut_ROC", "Fut_Conclusion", "Opt_Net_Call", "Opt_Net_Put", "Opt_Net_Pos", "Opt_Conclusion"]].merge(df_comp[["Participant", "Fut_Net_Pos", "Opt_Net_Call", "Opt_Net_Put", "Opt_Net_Pos"]], on="Participant", suffixes=("", "_Prev"))
    m["Fut Shift"] = m["Fut_Net_Pos"] - m["Fut_Net_Pos_Prev"]
    m["Call Shift"] = m["Opt_Net_Call"] - m["Opt_Net_Call_Prev"]
    m["Put Shift"] = m["Opt_Net_Put"] - m["Opt_Net_Put_Prev"]
    m["Opt Net Shift"] = m["Opt_Net_Pos"] - m["Opt_Net_Pos_Prev"]
    df_latest = m[["Participant", "Fut_Net_Pos_Prev", "Fut_Net_Pos", "Fut Shift", "Fut_Conclusion", "Opt_Net_Call_Prev", "Opt_Net_Call", "Call Shift", "Opt_Net_Put_Prev", "Opt_Net_Put", "Put Shift", "Opt_Net_Pos_Prev", "Opt_Net_Pos", "Opt Net Shift", "Opt_Conclusion"]].rename(columns={"Fut_Net_Pos_Prev": f"Fut ({prev_lbl})", "Fut_Net_Pos": f"Fut CarryFwd ({curr_lbl})", "Fut Shift": "Fut Shift (1D)", "Fut_Conclusion": "Futures Stance", "Opt_Net_Call_Prev": f"Call ({prev_lbl})", "Opt_Net_Call": f"Call CarryFwd ({curr_lbl})", "Call Shift": "Call Shift (1D)", "Opt_Net_Put_Prev": f"Put ({prev_lbl})", "Opt_Net_Put": f"Put CarryFwd ({curr_lbl})", "Put Shift": "Put Shift (1D)", "Opt_Net_Pos_Prev": f"Opt Net ({prev_lbl})", "Opt_Net_Pos": f"Opt Net CarryFwd ({curr_lbl})", "Opt Net Shift": "Opt Net Shift (1D)", "Opt_Conclusion": "Options Stance"})
    if nifty_close is not None and india_vix is not None:
        cf_pending, _ = build_pending_carryfwd_rows(df_study, df_today, selected_date, nifty_close, india_vix)
        if not cf_pending.empty:
            df_cf = pd.concat([cf_pending, df_cf], ignore_index=True)
    return df_cf, df_latest

def build_signal_ranking_tables(df_all: pd.DataFrame, df_study: pd.DataFrame, df_today: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    if df_study.empty or df_all.empty:
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()
    base_nifty = df_study[["OI_Date", "Date", "Net_Chg_Pts", "Day_Range_Pts"]].copy()
    today_idx = df_today.set_index("Client Type")
    metrics_spec = [("Puts — CarryFwd Net", "Opt_Net_Put", -1), ("Options Net (C-P) CarryFwd", "Opt_Net_Pos", +1), ("Options Net (C-P) 1D Flow", "Opt_Net_1D_Flow", +1), ("Futures — 1D Flow (ROC)", "Fut_ROC", +1), ("Futures — CarryFwd Net", "Fut_Net_Pos", +1), ("Calls — CarryFwd Net", "Opt_Net_Call", +1), ("Calls — 1D Flow (ROC)", "Opt_Call_ROC", +1), ("Puts — 1D Flow (ROC)", "Opt_Put_ROC", -1)]
    all_rows, prop_conc_df = [], pd.DataFrame()
    for p_key, p_lbl in [("Pro", "PROP (Pro)"), ("DII", "DII"), ("FII", "FII"), ("Client", "CLIENT (Retail)")]:
        sub = df_all[df_all["Client Type"] == p_key].copy()
        sub["Opt_Net_1D_Flow"] = sub["Opt_Call_ROC"] - sub["Opt_Put_ROC"]
        m = sub.merge(base_nifty, left_on="Date", right_on="OI_Date", how="inner")
        if m.empty: continue
        if p_key == "Pro":
            conc_rows = [{"Prop Options Setup": conc, "Sessions": len(grp), "Nifty Up %": round((grp["Net_Chg_Pts"] > 0).mean() * 100.0, 1), "Nifty Down %": round((grp["Net_Chg_Pts"] < 0).mean() * 100.0, 1), "Avg Next-Day Nifty (Pts)": round(float(grp["Net_Chg_Pts"].mean()), 1)} for conc, grp in m.groupby("Opt_Conclusion")]
            prop_conc_df = pd.DataFrame(conc_rows).sort_values("Avg Next-Day Nifty (Pts)", ascending=False).reset_index(drop=True)
        t_row = today_idx.loc[p_key] if p_key in today_idx.index else None
        for m_name, col, sign in metrics_spec:
            sig, y = m[col] * sign, m["Net_Chg_Pts"]
            valid = pd.DataFrame({"sig": sig, "y": y}).dropna()
            valid_nz = valid[(valid["sig"] != 0) & (valid["y"] != 0)]
            if len(valid_nz) < 3: continue
            match_all = round((((valid_nz["sig"] > 0) & (valid_nz["y"] > 0)) | ((valid_nz["sig"] < 0) & (valid_nz["y"] < 0))).mean() * 100.0, 1)
            big = valid_nz[valid_nz["y"].abs() >= 30]
            match_big = round((((big["sig"] > 0) & (big["y"] > 0)) | ((big["sig"] < 0) & (big["y"] < 0))).mean() * 100.0, 1) if len(big) >= 3 else match_all
            corr_r = _safe_corr(valid["sig"], valid["y"])
            bull_d, bear_d = valid[valid["sig"] > 0], valid[valid["sig"] < 0]
            curr_raw = float((t_row["Opt_Call_ROC"] if pd.notna(t_row["Opt_Call_ROC"]) else 0) - (t_row["Opt_Put_ROC"] if pd.notna(t_row["Opt_Put_ROC"]) else 0)) if (t_row is not None and col == "Opt_Net_1D_Flow") else (float(t_row[col]) if (t_row is not None and pd.notna(t_row[col])) else 0.0)
            curr_sig = curr_raw * sign
            curr_dir = "Bullish" if curr_sig > 0 else ("Bearish" if curr_sig < 0 else "Neutral")
            how_to_use = "✅ Follow Direct" if (match_big >= 55.0 and corr_r >= 0.05) else ("⚠️ Inverse / Contrarian" if (match_big <= 45.0 and corr_r <= -0.10) else ("🟢 Mild Direct Follow" if match_all >= 53.0 else "⚪ Secondary / Filter"))
            all_rows.append({"Participant": p_lbl, "Position / Metric": m_name, "Today's Value": curr_raw, "Today's Signal": curr_dir, "Next-Day Match %": match_all, "Match % (≥30 pts)": match_big, "Corr (r)": corr_r, "Avg Nifty (Bull)": round(float(bull_d["y"].mean()), 1) if len(bull_d) else None, "Avg Nifty (Bear)": round(float(bear_d["y"].mean()), 1) if len(bear_d) else None, "How Nifty Respects It": how_to_use})
    if not all_rows:
        return pd.DataFrame(), pd.DataFrame(), prop_conc_df
    df_all_rank = pd.DataFrame(all_rows).sort_values(["Match % (≥30 pts)", "Next-Day Match %", "Corr (r)"], ascending=[False, False, False]).reset_index(drop=True)
    df_all_rank.insert(0, "Rank", range(1, len(df_all_rank) + 1))
    df_prop_rank = df_all_rank[df_all_rank["Participant"] == "PROP (Pro)"].drop(columns=["Rank", "Participant"]).reset_index(drop=True)
    df_prop_rank.insert(0, "Prop Rank", range(1, len(df_prop_rank) + 1))
    return df_prop_rank, df_all_rank, prop_conc_df

def export_study_to_excel(df_daily_table, df_corr, df_all, df_vix_tf=None, df_vix_sd=None, df_sensex_vix_tf=None, df_sensex_vix_sd=None, df_carryfwd_daily=None, df_latest_compare=None, df_prop_rank=None) -> bytes:
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        if df_prop_rank is not None and not df_prop_rank.empty: df_prop_rank.to_excel(writer, sheet_name="Prop_Signal_Ranking", index=False)
        if df_carryfwd_daily is not None and not df_carryfwd_daily.empty: df_carryfwd_daily.to_excel(writer, sheet_name="CarryFwd_vs_Nifty", index=False)
        if df_latest_compare is not None and not df_latest_compare.empty: df_latest_compare.to_excel(writer, sheet_name="Latest_CarryFwd_Compare", index=False)
        row_cursor = 0
        for tbl in (df_vix_tf, df_vix_sd, df_sensex_vix_tf, df_sensex_vix_sd):
            if tbl is not None and not tbl.empty:
                tbl.to_excel(writer, sheet_name="VIX_Expected_Range", index=False, startrow=row_cursor)
                row_cursor += len(tbl) + 3
        df_daily_table.to_excel(writer, sheet_name="Daily_OI_vs_Candle", index=False)
        if not df_corr.empty: df_corr.to_excel(writer, sheet_name="Correlation_Matrix", index=False)
        df_raw_export = df_all.sort_values(["Date", "Participant"], ascending=[False, True]).copy()
        df_raw_export["Date"] = df_raw_export["Date"].dt.strftime("%d-%b-%Y")
        df_raw_export.to_excel(writer, sheet_name="Raw_OI_Data", index=False)
        for sheet_name in writer.sheets:
            ws = writer.sheets[sheet_name]
            ws.freeze_panes = "A2"
            for col in ws.columns:
                max_len = max((len(str(cell.value)) for cell in col if cell.value is not None), default=10)
                ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 38)
    return output.getvalue()

def build_next_day_verdict(df_day: pd.DataFrame, nifty_close: float, sensex_close: float, india_vix: float, global_summary: dict) -> tuple[str, str, str, str, str, str]:
    rows = df_day.set_index("Client Type")
    pro, fii = rows.loc["Pro"], rows.loc["FII"]
    dii = rows.loc["DII"] if "DII" in rows.index else None
    score, pro_net_put, pro_opt_conc = 0, float(pro["Opt_Net_Put"]), str(pro["Opt_Conclusion"])
    if pro_net_put < 0: score += 3; pro_put_lbl = f"Net Short Puts ({pro_net_put:+,.0f} • Bullish Floor)"
    elif pro_net_put > 0: score -= 2; pro_put_lbl = f"Net Long Puts ({pro_net_put:+,.0f} • Bearish/Cautious)"
    else: pro_put_lbl = "Flat Puts"
    if "Call Long Put Short Bullish" in pro_opt_conc: score += 2
    elif "Both Long" in pro_opt_conc: score -= 1
    dii_opt_1d = dii_fut_roc = 0.0
    if dii is not None:
        dii_opt_1d = float((dii["Opt_Call_ROC"] if pd.notna(dii["Opt_Call_ROC"]) else 0) - (dii["Opt_Put_ROC"] if pd.notna(dii["Opt_Put_ROC"]) else 0))
        dii_fut_roc = float(dii["Fut_ROC"]) if pd.notna(dii["Fut_ROC"]) else 0.0
        score += (1 if dii_opt_1d > 0 else (-1 if dii_opt_1d < 0 else 0)) + (1 if dii_fut_roc > 500 else (-1 if dii_fut_roc < -500 else 0))
    fii_fut_roc = float(fii["Fut_ROC"]) if pd.notna(fii["Fut_ROC"]) else 0.0
    score += 1 if fii_fut_roc >= 5000 else (-1 if fii_fut_roc <= -5000 else 0)
    if score >= 3: headline, css = f"🟢 NEXT-DAY BIAS: BULLISH (Prop Short-Put + DII Model Score: {score:+d})", "bias-bullish"
    elif score >= 1: headline, css = f"🟢 NEXT-DAY BIAS: MILDLY BULLISH (Prop + DII Model Score: {score:+d})", "bias-bullish"
    elif score <= -3: headline, css = f"🔴 NEXT-DAY BIAS: BEARISH (Prop Long-Put + Flow Score: {score:+d})", "bias-bearish"
    elif score <= -1: headline, css = f"🔴 NEXT-DAY BIAS: CAUTIOUS / BEARISH (Prop + Flow Score: {score:+d})", "bias-bearish"
    else: headline, css = f"🟡 NEXT-DAY BIAS: SIDEWAYS / VOLATILE (Mixed Prop & DII Score: {score:+d})", "bias-neutral"
    detail = f"<b>#1 Prop Puts:</b> {pro_put_lbl} ({pro_opt_conc}) | <b>DII Flow:</b> Fut 1D {dii_fut_roc:+,.0f}, Opt 1D {dii_opt_1d:+,.0f} | <b>FII 1D Fut:</b> {fii_fut_roc:+,.0f} (Net {fii['Fut_Net_Pos']:+,.0f} structural hedge)."
    daily_pct = india_vix / math.sqrt(365)
    nifty_pts = nifty_close * (daily_pct / 100.0)
    nifty_vix_html = f"🎯 <b>Daily Nifty Envelope (VIX {india_vix:.2f}):</b> <b>±{nifty_pts:,.0f} pts</b> (±{daily_pct:.2f}%)  |  🟢 <b>Support:</b> {nifty_close - nifty_pts:,.0f}  —  🔴 <b>Resistance:</b> {nifty_close + nifty_pts:,.0f}  |  ⚪ <b>Mid-Zone (±0.5 SD):</b> {nifty_close - nifty_pts * 0.5:,.0f} – {nifty_close + nifty_pts * 0.5:,.0f}<div class='env-bar'></div>"
    sensex_pts = sensex_close * (daily_pct / 100.0)
    sensex_vix_html = f"🎯 <b>Daily Sensex Envelope (VIX {india_vix:.2f}):</b> <b>±{sensex_pts:,.0f} pts</b> (±{daily_pct:.2f}%)  |  🟢 <b>Support:</b> {sensex_close - sensex_pts:,.0f}  —  🔴 <b>Resistance:</b> {sensex_close + sensex_pts:,.0f}  |  ⚪ <b>Mid-Zone (±0.5 SD):</b> {sensex_close - sensex_pts * 0.5:,.0f} – {sensex_close + sensex_pts * 0.5:,.0f}"
    mode_tag = "WEEKEND GLOBAL & NEWS RISK" if IS_WEEKEND else "LIVE GLOBAL & MEDIA PULSE"
    news_strip_html = f"🌍 <b>{mode_tag} ({global_summary['avg_score']:+.2f} • {global_summary['risk_label']}):</b> Moneycontrol • Bloomberg • Reuters • ET • WION • Dhan • FYERS  |  <i>Top Wire ({global_summary['top_source']}):</i> {global_summary['top_headline']}"
    return headline, css, detail, nifty_vix_html, sensex_vix_html, news_strip_html

def _fmt_k(val: float) -> str:
    if pd.isna(val): return "0"
    av, sign = abs(val), ("+" if val >= 0 else "-")
    return f"{sign}{av/100000:.2f}L" if av >= 100000 else f"{sign}{av/1000:.1f}K"

def build_institutional_strategies(df_day: pd.DataFrame, nifty_close: float, india_vix: float) -> dict:
    rows = df_day.set_index("Client Type")
    fii, pro, cli, dii = rows.loc["FII"], rows.loc["Pro"], rows.loc["Client"], rows.loc["DII"]
    daily_move_pts = max(60.0, round((nifty_close * (india_vix / 100.0) / math.sqrt(365)) / 5.0) * 5.0)
    upper_trap_low = round((nifty_close + daily_move_pts * 0.35) / 5.0) * 5.0
    upper_trap_high = round((nifty_close + daily_move_pts * 0.50) / 5.0) * 5.0
    lower_trigger = round((nifty_close - daily_move_pts * 0.35) / 5.0) * 5.0
    deep_target = round((nifty_close - daily_move_pts * 0.90) / 5.0) * 5.0
    upside_target = round((nifty_close + daily_move_pts * 0.95) / 5.0) * 5.0
    fii_pro_puts = fii["Opt_Net_Put"] + pro["Opt_Net_Put"]
    inst_long_puts = fii["Opt_Net_Put"] + pro["Opt_Net_Put"] + dii["Opt_Net_Put"]
    inst_long_calls = fii["Opt_Net_Call"] + pro["Opt_Net_Call"] + dii["Opt_Net_Call"]
    if cli["Opt_Net_Put"] < -25000 and (abs(cli["Opt_Net_Put"]) >= abs(cli["Opt_Net_Call"]) or cli["Fut_Net_Pos"] > 0):
        vuln_summary = f"<b>Retail Vulnerability:</b> Clients hold <b>{_fmt_k(cli['Opt_Net_Put'])} Net Short Puts</b> and <b>{_fmt_k(cli['Fut_Net_Pos'])} Net Futures</b>. Institutions hold <b>{_fmt_k(inst_long_puts)} Net Long Puts</b>."
        strategies = [
            {"Strategy": "1. The Opening Spike Trap (Most Likely)", "Execution": f"Push Nifty toward <b>{upper_trap_low:,.0f}–{upper_trap_high:,.0f}</b>, then slam below <b>{nifty_close:,.0f}</b>.", "Outcome": f"<b>FII + Prop Win.</b> Below <b>{lower_trigger:,.0f}</b> forces retail put covering."},
            {"Strategy": "2. Direct Gap-Down & Trend Flush", "Execution": f"Open below <b>{lower_trigger:,.0f}</b> and press toward <b>{deep_target:,.0f}</b>.", "Outcome": "<b>FII + Prop Win Immediately.</b>"},
            {"Strategy": '3. The "Pain Trade" (Upside Breakout)', "Execution": f"Sustaining above <b>{upper_trap_high:,.0f}</b> forces FII short covering.", "Outcome": "<b>Prop + Retail Win.</b>"},
        ]
    elif cli["Opt_Net_Call"] < -25000:
        vuln_summary = f"<b>Retail Vulnerability:</b> Clients hold <b>{_fmt_k(cli['Opt_Net_Call'])} Net Short Calls</b>. Institutions hold <b>{_fmt_k(inst_long_calls)} Net Long Calls</b>."
        strategies = [
            {"Strategy": "1. Opening Dip Trap (Most Likely)", "Execution": f"Dip toward <b>{lower_trigger:,.0f}</b>, then reclaim <b>{nifty_close:,.0f}</b>.", "Outcome": "<b>FII + Prop Win.</b>"},
            {"Strategy": "2. Direct Gap-Up Squeeze", "Execution": f"Open above <b>{upper_trap_high:,.0f}</b> toward <b>{upside_target:,.0f}</b>.", "Outcome": "<b>FII + Prop Win Immediately.</b>"},
            {"Strategy": '3. The "Pain Trade" (Breakdown)', "Execution": f"Sustaining below <b>{lower_trigger:,.0f}</b> toward <b>{deep_target:,.0f}</b>.", "Outcome": "<b>Retail Call-Writers Win.</b>"},
        ]
    else:
        vuln_summary = f"<b>Balanced Positioning:</b> Clients hold <b>{_fmt_k(cli['Opt_Net_Call'])} Net Calls</b> and <b>{_fmt_k(cli['Opt_Net_Put'])} Net Puts</b>."
        strategies = [
            {"Strategy": "1. Range-Bound Theta Harvest", "Execution": f"Pin Nifty between <b>{lower_trigger:,.0f}</b> and <b>{upper_trap_high:,.0f}</b>.", "Outcome": "<b>Option Writers Win.</b>"},
            {"Strategy": "2. Stop-Hunt Sweep & Reversal", "Execution": "Spike and snap back to close.", "Outcome": "<b>Prop Desks Win.</b>"},
            {"Strategy": "3. Trend Expansion on VIX Spike", "Execution": f"Close outside <b>{lower_trigger:,.0f}–{upper_trap_high:,.0f}</b>.", "Outcome": "<b>Trend Followers Win.</b>"},
        ]
    morning_watch = f"🔴 <b>Bearish Trap:</b> Reject <b>{upper_trap_low:,.0f}–{upper_trap_high:,.0f}</b> → <b>{deep_target:,.0f}</b><br>🟢 <b>Bullish Invalidation:</b> Hold above <b>{upper_trap_high:,.0f}</b> → <b>{upside_target:,.0f}</b>"
    return {"vuln_summary": vuln_summary, "strategies": strategies, "morning_watch": morning_watch}

def build_short_term_daily_view(df_day: pd.DataFrame, nifty_close: float, india_vix: float) -> dict:
    rows = df_day.set_index("Client Type")
    fii, pro = rows.loc["FII"], rows.loc["Pro"]
    daily_move_pts = max(60.0, round((nifty_close * (india_vix / 100.0) / math.sqrt(365)) / 5.0) * 5.0)
    scalp_up, scalp_dn = round((nifty_close + daily_move_pts * 0.35) / 5.0) * 5.0, round((nifty_close - daily_move_pts * 0.35) / 5.0) * 5.0
    ext_up, ext_dn = round((nifty_close + daily_move_pts * 0.80) / 5.0) * 5.0, round((nifty_close - daily_move_pts * 0.80) / 5.0) * 5.0
    def _card(r, label):
        fut_roc = 0.0 if pd.isna(r["Fut_ROC"]) else float(r["Fut_ROC"])
        c_roc = 0.0 if pd.isna(r["Opt_Call_ROC"]) else float(r["Opt_Call_ROC"])
        p_roc = 0.0 if pd.isna(r["Opt_Put_ROC"]) else float(r["Opt_Put_ROC"])
        opt_dir = 1 if (c_roc > 0 and p_roc < 0) else (-1 if (c_roc < 0 and p_roc > 0) else 0)
        tot = (1 if fut_roc > 500 else (-1 if fut_roc < -500 else 0)) + opt_dir
        bias, badge = ("INTRADAY BULLISH", "badge-bull") if tot >= 2 else (("MILD BULLISH FLOW", "badge-bull") if tot == 1 else (("INTRADAY BEARISH", "badge-bear") if tot <= -2 else (("MILD BEARISH FLOW", "badge-bear") if tot == -1 else ("TWO-WAY / SCALP", "badge-neut"))))
        return {"label": label, "bias": bias, "badge": badge, "fut_roc": fut_roc, "c_roc": c_roc, "p_roc": p_roc, "fut_action": r["Fut_Conclusion"], "opt_action": r["Opt_Conclusion"], "score": tot}
    fii_d, pro_d = _card(fii, "FII — Today's 1D Flow"), _card(pro, "PROP — Today's 1D Flow")
    comb_fut_roc = fii_d["fut_roc"] + pro_d["fut_roc"]
    comb_score = fii_d["score"] + pro_d["score"]
    if comb_score >= 2:
        st_headline, st_css = "⚡ SHORT-TERM DAILY BIAS: BUY ON DIPS", "bias-bullish"
        st_strategies = [{"Setup": "1. Opening Dip Buy", "Trigger": f"Dip to <b>{scalp_dn:,.0f}–{nifty_close:,.0f}</b>", "Plan": f"Target <b>{scalp_up:,.0f} → {ext_up:,.0f}</b>"}]
    elif comb_score <= -2:
        st_headline, st_css = "⚡ SHORT-TERM DAILY BIAS: SELL ON RISE", "bias-bearish"
        st_strategies = [{"Setup": "1. Opening Spike Fade", "Trigger": f"Bounce to <b>{nifty_close:,.0f}–{scalp_up:,.0f}</b>", "Plan": f"Target <b>{scalp_dn:,.0f} → {ext_dn:,.0f}</b>"}]
    else:
        st_headline, st_css = "⚡ SHORT-TERM DAILY BIAS: TWO-WAY SCALP", "bias-neutral"
        st_strategies = [{"Setup": "1. Play Boundaries", "Trigger": f"Outside <b>{scalp_dn:,.0f}–{scalp_up:,.0f}</b>", "Plan": f"Target <b>{ext_up:,.0f}</b> or <b>{ext_dn:,.0f}</b>"}]
    return {"headline": st_headline, "css": st_css, "fii": fii_d, "pro": pro_d, "alignment_note": f"Combined FII+Prop Futures ROC: <b>{_fmt_k(comb_fut_roc)}</b>", "strategies": st_strategies}

def style_sentiment(val: str) -> str:
    if not isinstance(val, str): return ""
    v = val.lower()
    if "bullish" in v or "✅" in v or "positive" in v or "expanded" in v: return "background-color: rgba(16, 185, 129, 0.22); color: #6ee7b7; font-weight: 700;"
    if "bearish" in v or "cautious" in v or "risk" in v or "⚠️" in v or "trap" in v or "inverse" in v or "contrarian" in v: return "background-color: rgba(239, 68, 68, 0.22); color: #fca5a5; font-weight: 700;"
    return "background-color: rgba(148, 163, 184, 0.14); color: #cbd5e1;"

def style_pos_neg(val) -> str:
    if pd.isna(val) or not isinstance(val, (int, float)): return ""
    return "color: #34d399; font-weight: 700;" if val > 0 else ("color: #f87171; font-weight: 700;" if val < 0 else "")

# -----------------------------------------------------------------------------
# 4. SIDEBAR, AUTO-REFRESH & DATA LOADING
# -----------------------------------------------------------------------------
if "custom_narratives" not in st.session_state:
    st.session_state["custom_narratives"] = []

with st.sidebar:
    st.title("⚙️ PASR Controls")
    refresh_label = st.selectbox("⏱️ Auto-Refresh Interval", options=list(REFRESH_OPTIONS.keys()), index=0)
    refresh_sec = REFRESH_OPTIONS[refresh_label]
    if st.button("🔄 Refresh All Live Data & News Now", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    if refresh_sec > 0:
        components.html(f"<div style='font-family:sans-serif;font-size:12px;color:#e0f2fe;background:#0f2942;padding:6px 10px;border-radius:8px;border:1px solid #0ea5e9;text-align:center;'>⏳ Next Auto-Refresh in <b id='pasr-cd'>--:--</b></div><script>let sec={refresh_sec};const el=document.getElementById('pasr-cd');function tick(){{const m=Math.floor(sec/60),s=sec%60;el.innerText=String(m).padStart(2,'0')+':'+String(s).padStart(2,'0');if(sec<=0)window.parent.location.reload();else{{sec--;setTimeout(tick,1000);}}}}tick();</script>", height=42)
    st.divider()
    oi_window_choice = st.radio("OI & Candle Backtest Window", ["3 Months (~65 Sessions)", "1 Month (~22 Sessions)"], index=0)
    target_sessions = 66 if "3 Months" in oi_window_choice else 23
    data_source = st.radio("NSE F&O Data Source", ["Live NSE Archives (+ Fallback)", "Upload Workbook / NSE CSV"])
    if data_source == "Live NSE Archives (+ Fallback)":
        with st.spinner(f"Fetching {target_sessions - 1} sessions of NSE Participant-Wise OI..."):
            raw_df = fetch_nse_oi_history(num_trading_days=target_sessions)
        if raw_df.empty or raw_df["Date"].nunique() < 2:
            raw_df = build_builtin_fallback_df(target_sessions)
    else:
        uploaded = st.file_uploader("Upload Workbook (.xlsm/.xlsx) or NSE CSV", type=["xlsm", "xlsx", "csv"])
        raw_df = load_from_excel_or_csv(uploaded) if uploaded else build_builtin_fallback_df(target_sessions)

live_markets = fetch_all_live_markets()
global_alerts, global_summary = fetch_global_risk_intelligence()
fno_stock_cards, sector_scores = fetch_fno_stock_intelligence()
mkt_lookup = {m["Name"]: m for m in live_markets}
vix_live, _ = fetch_yahoo_quote("^INDIAVIX")
default_vix = round(vix_live, 2) if vix_live else 12.66
default_nifty = round(mkt_lookup["Nifty 50"]["Price"], 2)
default_sensex = round(mkt_lookup["Sensex"]["Price"], 2)
nifty_hist_df = fetch_yahoo_ohlc_history("^NSEI", range_str="6mo")
vix_hist_df = fetch_yahoo_ohlc_history("^INDIAVIX", range_str="6mo")

with st.sidebar:
    st.divider()
    india_vix_val = st.number_input("India VIX", value=default_vix, step=0.10)
    nifty_close_val = st.number_input("Nifty 50 Reference", value=default_nifty, step=10.0)
    sensex_close_val = st.number_input("Sensex Reference", value=default_sensex, step=50.0)

df_all = compute_metrics(raw_df)
valid_dates = sorted(df_all["Date"].unique())[1:]

with st.sidebar:
    st.divider()
    selected_date = st.selectbox("Primary Session Date", options=list(reversed(valid_dates)), format_func=lambda d: pd.Timestamp(d).strftime("%d %b %Y (%a)"))
    compare_options = [d for d in reversed(valid_dates) if d != selected_date] or list(reversed(valid_dates))
    compare_date = st.selectbox("Compare Session Date", options=compare_options, format_func=lambda d: pd.Timestamp(d).strftime("%d %b %Y (%a)"))

df_today = df_all[df_all["Date"] == selected_date].set_index("Client Type").loc[PARTICIPANTS].reset_index()
df_comp = df_all[df_all["Date"] == compare_date].set_index("Client Type").loc[PARTICIPANTS].reset_index()
df_study, study_stats, df_corr = build_oi_candle_vix_study(df_all, nifty_hist_df, vix_hist_df)
df_prop_rank, df_all_rank, df_prop_conc = build_signal_ranking_tables(df_all, df_study, df_today)
nifty_oc = fetch_nse_option_chain_top_oi("NIFTY", spot_fallback=nifty_close_val)

# -----------------------------------------------------------------------------
# 5. HEADER, TELEMETRY, NEXT-DAY BIAS BANNER & PROP DESK WINDOW
# -----------------------------------------------------------------------------
ticker_spans = [f'<span class="tk-item"><span class="tk-sym">{m["Name"].upper()}</span> {m["Price"]:,.2f} <span class="{"tk-up" if m["Pct"]>=0 else "tk-dn"}">{m["Pct"]:+.2f}%</span></span>' for m in live_markets[:12]]
st.markdown(f'<div class="ticker-wrap"><div class="ticker-move">{"".join(ticker_spans)}</div></div>', unsafe_allow_html=True)

status_pill = '<span class="badge badge-wknd">🌙 WEEKEND GLOBAL MODE</span>' if IS_WEEKEND else '<span class="badge badge-bull">● LIVE AUTO-SYNC</span>'
st.markdown(f'<div class="cmd-header"><div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;"><div><div class="main-headline">📊 PASR — NSE PARTICIPANT-WISE OI STRATEGY DASHBOARD</div><div class="sub-headline">LIVE F&O OPEN INTEREST, GLOBAL NEWS & MARKET SENTIMENT ENGINE</div></div><div style="text-align:right;"><span class="badge badge-cyan">[STRATEGY: LIVE OI & SENTIMENT ACTIVE]</span>{status_pill}<div style="font-size:0.74rem;color:#94a3b8;margin-top:4px;">Updated: <b>{NOW_IST.strftime("%d %b %Y, %I:%M:%S %p IST")}</b></div></div></div></div>', unsafe_allow_html=True)

headline, css_class, detail_html, nifty_vix_html, sensex_vix_html, news_strip_html = build_next_day_verdict(df_today, nifty_close_val, sensex_close_val, india_vix_val, global_summary)
st.markdown(f'<div class="bias-banner {css_class}"><div style="font-size:1.08rem;font-weight:800;margin-bottom:4px;">{headline}</div><div style="font-size:0.89rem;line-height:1.45;">{detail_html}</div><div class="vix-strip">{nifty_vix_html}</div><div class="vix-strip">{sensex_vix_html}</div><div class="vix-strip">{news_strip_html}</div></div>', unsafe_allow_html=True)

pro_today = df_today[df_today["Client Type"] == "Pro"].iloc[0]
pro_prev = df_comp[df_comp["Client Type"] == "Pro"].iloc[0]
pro_put_net, pro_call_net, pro_fut_net = float(pro_today["Opt_Net_Put"]), float(pro_today["Opt_Net_Call"]), float(pro_today["Fut_Net_Pos"])
pro_fut_roc, pro_opt_net, pro_opt_conc = float(pro_today["Fut_ROC"]) if pd.notna(pro_today["Fut_ROC"]) else 0.0, float(pro_today["Opt_Net_Pos"]), str(pro_today["Opt_Conclusion"])
prop_dir_title = "🟢 FOLLOW BULLISH (Prop Writing Puts)" if pro_put_net < 0 else ("⚠️ CAUTIOUS / TRAP RISK" if "Both Long" in pro_opt_conc else "🔴 FOLLOW BEARISH / CAPPED")

st.markdown(f'<div class="prop-window"><div class="prop-window-title">🏆 PROP (PRO) DESK COMMAND WINDOW</div><div class="prop-grid"><div class="prop-box"><div style="font-size:0.68rem;color:#fbbf24;font-weight:800;">PROP PUTS CARRYFWD</div><div style="font-size:1.25rem;font-weight:900;">{pro_put_net:+,.0f}</div></div><div class="prop-box"><div style="font-size:0.68rem;color:#38bdf8;font-weight:800;">PROP OPTIONS (C-P)</div><div style="font-size:1.25rem;font-weight:900;">{pro_opt_net:+,.0f}</div></div><div class="prop-box"><div style="font-size:0.68rem;color:#38bdf8;font-weight:800;">PROP FUTURES</div><div style="font-size:1.25rem;font-weight:900;">{pro_fut_net:+,.0f}</div></div><div class="prop-box"><div style="font-size:0.68rem;color:#fbbf24;font-weight:800;">NEXT-DAY ACTION</div><div style="font-size:0.86rem;font-weight:800;">{prop_dir_title}</div></div></div></div>', unsafe_allow_html=True)

if not df_prop_rank.empty:
    with st.expander("🥇 Prop Position Ranking & Participant Leaderboard", expanded=True):
        st.dataframe(df_prop_rank.style.format({"Today's Value": "{:+,.0f}", "Next-Day Match %": "{:.1f}%", "Match % (≥30 pts)": "{:.1f}%", "Corr (r)": "{:+.2f}", "Avg Nifty (Bull)": "{:+,.1f}", "Avg Nifty (Bear)": "{:+,.1f}"}, na_rep="—"), use_container_width=True, hide_index=True)

# -----------------------------------------------------------------------------
# SECTION 1: LIVE SIGNAL CARDS
# -----------------------------------------------------------------------------
st.markdown('<div class="section-header">1. Live Signal Cards (Score -10 to +10)</div>', unsafe_allow_html=True)
def render_market_grid(items):
    cards = []
    for m in items:
        sent = derive_channel_sentiments(m["Name"], m["Pct"], global_summary["avg_score"])
        cards.append(f'<div class="mkt-card {sent["CardCls"]}"><div><div style="font-weight:800;font-size:0.84rem;">{m["Name"].upper()}</div><div style="font-size:1.25rem;font-weight:900;">{sent["Score10"]:+.1f} <span style="font-size:0.85rem;color:#cbd5e1;">({m["Price"]:,.2f})</span></div><span class="badge {sent["Badge"]}">{sent["Overall"]}</span> {make_sparkline_svg(sent["Score10"])}</div><div style="font-size:0.7rem;color:#cbd5e1;"><b>Ret:</b> {sent["Retail"]}</div></div>')
    st.markdown(f'<div class="mkt-grid">{"".join(cards)}</div>', unsafe_allow_html=True)

render_market_grid([m for m in live_markets if m["Group"] == "Indian Indices"])
render_market_grid([m for m in live_markets if m["Group"] == "Core Macro & Crypto"])

# -----------------------------------------------------------------------------
# SECTION 2: GLOBAL NEWS & F&O STOCK WATCH
# -----------------------------------------------------------------------------
st.markdown('<div class="section-header">2. Global News & F&O Stock Watch</div>', unsafe_allow_html=True)
col_geo, col_fno = st.columns([1, 1.08])
with col_geo:
    st.markdown('<div class="news-panel"><div style="font-weight:800;color:#38bdf8;margin-bottom:8px;">🌍 GLOBAL RISK INTELLIGENCE</div>' + "".join(f'<div class="news-row"><div class="score-pill {"score-neg" if a["Score"]<0 else "score-pos"}">{a["Score"]:+.2f}</div><div><div class="cat-tag">{a["Category"]}</div><div style="font-size:0.82rem;">{a["Headline"]}</div></div></div>' for a in global_alerts) + "</div>", unsafe_allow_html=True)
with col_fno:
    for idx, scard in enumerate(fno_stock_cards):
        with st.expander(f"{scard['Symbol']} | {scard['Score10']:+.1f} {scard['Label']} — {scard['Sector']}", expanded=(idx < 2)):
            for h in scard["Headlines"]:
                st.markdown(f'<div class="news-row"><div class="score-pill {"score-neg" if h["Score"]<0 else "score-pos"}">{h["Score"]:+.2f}</div><div style="font-size:0.81rem;">{h["Headline"]} <span style="color:#94a3b8;">({h["Source"]})</span></div></div>', unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# SECTION 3: VIX RANGES (365-DAY ROUNDED), CARRY-FWD & EXCEL EXPORT
# -----------------------------------------------------------------------------
st.markdown(f'<div class="section-header">3. Nifty & Sensex VIX Range Tables (VIX / √365, Rounded) & Excel Export</div>', unsafe_allow_html=True)
df_vix_tf, df_vix_sd = build_vix_expected_range_tables(nifty_close_val, india_vix_val)
df_sensex_vix_tf, df_sensex_vix_sd = build_vix_expected_range_tables(sensex_close_val, india_vix_val)

vt1, vt2 = st.columns(2)
with vt1:
    st.caption("**Nifty 50 — Timeframe Ranges (Rounded)**")
    st.dataframe(df_vix_tf.style.format({"Expected Move (%)": "±{:.2f}%", "Expected Pts (±)": "±{:,.0f}", "Lower Range (Support)": "{:,.0f}", "Upper Range (Resistance)": "{:,.0f}"}), use_container_width=True, hide_index=True)
with vt2:
    st.caption("**Nifty 50 — Intraday SD Bands (VIX / √365, Rounded)**")
    st.dataframe(df_vix_sd.style.format({"Points from Close (±)": "±{:,.0f}", "Downside Level (Support / PE)": "{:,.0f}", "Upside Level (Resistance / CE)": "{:,.0f}"}), use_container_width=True, hide_index=True)

svt1, svt2 = st.columns(2)
with svt1:
    st.caption("**Sensex — Timeframe Ranges (Rounded)**")
    st.dataframe(df_sensex_vix_tf.style.format({"Expected Move (%)": "±{:.2f}%", "Expected Pts (±)": "±{:,.0f}", "Lower Range (Support)": "{:,.0f}", "Upper Range (Resistance)": "{:,.0f}"}), use_container_width=True, hide_index=True)
with svt2:
    st.caption("**Sensex — Intraday SD Bands (VIX / √365, Rounded)**")
    st.dataframe(df_sensex_vix_sd.style.format({"Points from Close (±)": "±{:,.0f}", "Downside Level (Support / PE)": "{:,.0f}", "Upside Level (Resistance / CE)": "{:,.0f}"}), use_container_width=True, hide_index=True)

if not df_study.empty:
    display_study = df_study[["OI_Date", "Date", "Prev_Close", "Open", "High", "Low", "Close", "Net_Chg_Pts", "Prev_VIX", "VIX_Exp_Pts", "VIX_Lower", "VIX_Upper", "Day_Range_Pts", "Range_Status", "BigPlayer_Bias", "FII_Fut_ROC", "Pro_Fut_ROC", "Client_Fut_ROC", "DII_Fut_ROC", "Candle_Behavior", "Follow_Verdict"]].copy()
    display_study["OI_Date"] = display_study["OI_Date"].dt.strftime("%d %b %Y")
    display_study["Date"] = display_study["Date"].dt.strftime("%d %b %Y")
    display_study = display_study.rename(columns={"OI_Date": "CarryFwd From (T-1)", "Date": "Trade Date (T)", "Prev_Close": "Prev Close", "Open": "Nifty Open", "High": "Nifty High", "Low": "Nifty Low", "Close": "Nifty Close", "Net_Chg_Pts": "Nifty Chg (Pts)", "Prev_VIX": "India VIX", "VIX_Exp_Pts": "VIX Range (±Pts)", "VIX_Lower": "VIX Lower (Support)", "VIX_Upper": "VIX Upper (Resistance)", "Day_Range_Pts": "Actual Range (Pts)", "Range_Status": "Range Status", "BigPlayer_Bias": "Big Player Bias", "FII_Fut_ROC": "FII Fut ROC", "Pro_Fut_ROC": "Prop Fut ROC", "Client_Fut_ROC": "Retail Fut ROC", "DII_Fut_ROC": "DII Fut ROC", "Candle_Behavior": "Candle Type", "Follow_Verdict": "Result"})
    _, master_pending = build_pending_carryfwd_rows(df_study, df_today, selected_date, nifty_close_val, india_vix_val)
    if not master_pending.empty:
        display_study = pd.concat([master_pending, display_study], ignore_index=True)
    df_carryfwd_daily, df_latest_compare = build_carryfwd_comparison_tables(df_study, df_today, df_comp, selected_date, compare_date, nifty_close=nifty_close_val, india_vix=india_vix_val)
    excel_bytes = export_study_to_excel(display_study, df_corr, df_all, df_vix_tf, df_vix_sd, df_sensex_vix_tf, df_sensex_vix_sd, df_carryfwd_daily, df_latest_compare, df_prop_rank)
    st.download_button("📥 Export CarryFwd + Master + VIX (.xlsx)", data=excel_bytes, file_name=f"PASR_CarryFwd_Nifty_VIX_OI_{pd.Timestamp(selected_date).strftime('%Y%m%d')}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
    st.dataframe(display_study.style.format({"Prev Close": "{:,.1f}", "Nifty Open": "{:,.1f}", "Nifty High": "{:,.1f}", "Nifty Low": "{:,.1f}", "Nifty Close": "{:,.1f}", "Nifty Chg (Pts)": "{:+,.0f}", "India VIX": "{:.2f}", "VIX Range (±Pts)": "{:,.0f}", "VIX Lower (Support)": "{:,.0f}", "VIX Upper (Resistance)": "{:,.0f}", "Actual Range (Pts)": "{:,.0f}", "FII Fut ROC": "{:+,.0f}", "Prop Fut ROC": "{:+,.0f}", "Retail Fut ROC": "{:+,.0f}", "DII Fut ROC": "{:+,.0f}"}, na_rep="—"), use_container_width=True, hide_index=True)
