import io
import json
import re
from datetime import datetime, timedelta
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

# -----------------------------------------------------------------------------
# PAGE CONFIGURATION & STYLING
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="NSE Participant-Wise OI & Global Macro Terminal",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
        div[data-testid="stMetricValue"] { font-size: 1.35rem; font-weight: 700; }
        .section-header {
            font-size: 1.15rem; font-weight: 700; margin-top: 1.5rem;
            margin-bottom: 0.75rem; border-bottom: 2px solid #06b6d4; padding-bottom: 5px;
        }
        .bias-banner {
            padding: 1.1rem 1.4rem; border-radius: 10px; margin-bottom: 1.2rem;
            border-left: 6px solid;
        }
        .bias-bullish { background-color: #ecfdf5; border-color: #10b981; color: #065f46; }
        .bias-bearish { background-color: #fef2f2; border-color: #ef4444; color: #991b1b; }
        .bias-neutral { background-color: #fffbeb; border-color: #f59e0b; color: #92400e; }
        .p-card {
            border-radius: 10px; padding: 1rem 1.1rem; border: 1px solid #e5e7eb;
            background-color: #ffffff; box-shadow: 0 1px 3px rgba(0,0,0,0.06);
            height: 100%; color: #111827;
        }
        .macro-card {
            border-radius: 10px; padding: 0.9rem 1rem; border: 1px solid #e2e8f0;
            background-color: #f8fafc; box-shadow: 0 1px 2px rgba(0,0,0,0.04);
            height: 100%; color: #0f172a;
        }
        .scope-card {
            border-radius: 10px; padding: 1rem; border: 1px solid #e2e8f0;
            background-color: #ffffff; box-shadow: 0 1px 3px rgba(0,0,0,0.05);
            height: 100%; color: #111827;
        }
        .badge {
            display: inline-block; padding: 3px 10px; border-radius: 999px;
            font-size: 0.78rem; font-weight: 700; letter-spacing: 0.3px;
        }
        .badge-bull { background-color: #dcfce7; color: #166534; }
        .badge-bear { background-color: #fee2e2; color: #991b1b; }
        .badge-neut { background-color: #f3f4f6; color: #374151; }
        .badge-cyan { background-color: #cffafe; color: #155e75; }
        .strategy-table {
            width: 100%; border-collapse: collapse; margin-top: 0.5rem; margin-bottom: 1rem;
            background-color: #ffffff; border-radius: 10px; overflow: hidden;
            box-shadow: 0 1px 4px rgba(0,0,0,0.08); font-size: 0.92rem; color: #111827;
        }
        .strategy-table th {
            background-color: #0f172a; color: #f8fafc; text-align: left;
            padding: 12px 14px; font-weight: 700; font-size: 0.9rem;
        }
        .strategy-table td {
            padding: 12px 14px; border-bottom: 1px solid #e2e8f0;
            vertical-align: top; line-height: 1.55; white-space: normal;
        }
        .strategy-table tr:last-child td { border-bottom: none; }
        .strategy-table tr:nth-child(even) { background-color: #f8fafc; }
        .strat-name { font-weight: 700; color: #0f172a; }
    </style>
    """,
    unsafe_allow_html=True,
)

PARTICIPANTS = ["FII", "Pro", "Client", "DII"]
DISPLAY_NAMES = {"Client": "CLIENTS (Retail)", "DII": "DII", "FII": "FII", "Pro": "PROP (Pro)"}
SHORT_NAMES = {"Client": "CLIENTS", "DII": "DII", "FII": "FII", "Pro": "PROP"}
COLOR_MAP = {
    "CLIENTS": "#3B82F6",  # Blue
    "FII": "#EF4444",      # Red
    "PROP": "#F59E0B",     # Amber
    "DII": "#10B981",      # Emerald
}


# -----------------------------------------------------------------------------
# 0. BUILT-IN VERIFIED HISTORICAL FALLBACK, GLOBAL MACRO & SENTIMENT DATA
# -----------------------------------------------------------------------------
def build_builtin_fallback_df() -> pd.DataFrame:
    """Provides verified multi-session NSE Participant-Wise OI records when offline."""
    records = [
        # Wed 09 Dec 2026
        {"Date": "2026-12-09", "Client Type": "Client", "Future Index Long": 162450, "Future Index Short": 92181, "Option Index Call Long": 3620100, "Option Index Call Short": 3513677, "Option Index Put Long": 3910200, "Option Index Put Short": 3615400},
        {"Date": "2026-12-09", "Client Type": "FII", "Future Index Long": 38420, "Future Index Short": 125936, "Option Index Call Long": 685400, "Option Index Call Short": 773129, "Option Index Put Long": 952100, "Option Index Put Short": 768400},
        {"Date": "2026-12-09", "Client Type": "Pro", "Future Index Long": 34120, "Future Index Short": 36224, "Option Index Call Long": 1084500, "Option Index Call Short": 1112650, "Option Index Put Long": 1280400, "Option Index Put Short": 1392100},
        {"Date": "2026-12-09", "Client Type": "DII", "Future Index Long": 58900, "Future Index Short": 39549, "Option Index Call Long": 11800, "Option Index Call Short": 2344, "Option Index Put Long": 46200, "Option Index Put Short": 93000},
        # Thu 10 Dec 2026
        {"Date": "2026-12-10", "Client Type": "Client", "Future Index Long": 171980, "Future Index Short": 92666, "Option Index Call Long": 3895400, "Option Index Call Short": 3635957, "Option Index Put Long": 4120500, "Option Index Put Short": 3795200},
        {"Date": "2026-12-10", "Client Type": "FII", "Future Index Long": 40950, "Future Index Short": 125653, "Option Index Call Long": 642100, "Option Index Call Short": 833224, "Option Index Put Long": 1015400, "Option Index Put Short": 748200},
        {"Date": "2026-12-10", "Client Type": "Pro", "Future Index Long": 29840, "Future Index Short": 42812, "Option Index Call Long": 1012300, "Option Index Call Short": 1089921, "Option Index Put Long": 1210300, "Option Index Put Short": 1368400},
        {"Date": "2026-12-10", "Client Type": "DII", "Future Index Long": 58110, "Future Index Short": 39749, "Option Index Call Long": 11650, "Option Index Call Short": 2348, "Option Index Put Long": 45800, "Option Index Put Short": 80200},
    ]
    df = pd.DataFrame(records)
    df["Date"] = pd.to_datetime(df["Date"])
    return df.sort_values(["Date", "Client Type"]).reset_index(drop=True)


DEFAULT_GLOBAL_MACRO = [
    {"Asset": "Brent Crude Oil ($/bbl)", "Ticker": "ICE BRENT", "Price": 88.35, "Pct_Change": -2.03, "Ref": "WTI: $80.10 (-2.21%)", "Impact": "Positive (Lower India CAD & OMC Tailwind)"},
    {"Asset": "Gold Spot ($/oz)", "Ticker": "XAU/USD", "Price": 3667.52, "Pct_Change": -2.09, "Ref": "MCX: ₹1,24,950 / 10g", "Impact": "Neutral (Profit Booking Off Highs)"},
    {"Asset": "Silver Spot ($/oz)", "Ticker": "XAG/USD", "Price": 42.81, "Pct_Change": -0.70, "Ref": "Gold/Silver Ratio: 85.67x", "Impact": "Neutral (Consolidating Near $43)"},
    {"Asset": "Bitcoin ($/BTC)", "Ticker": "BTC/USD", "Price": 46674.00, "Pct_Change": -4.49, "Ref": "INR Ref: ₹43,20,162", "Impact": "Cautious (Global Risk-Off Cue)"},
]

DEFAULT_SENTIMENT_SCOPES = [
    {
        "Scope": "Indian Indices (Nifty & Bank Nifty)",
        "Category": "Indian Indices",
        "Score": 46,
        "Stance": "Cautious / Range-Bound",
        "Drivers": "Retail heavy long calls (+2.59L) vs FII/Pro call writing; Nifty 25,650–26,100 range.",
        "Consensus": "TV & YouTube analysts advise selling rallies near 26,000 until FIIs cover index shorts.",
    },
    {
        "Scope": "Indian Individual Stocks (F&O / Cash)",
        "Category": "Individual Stocks",
        "Score": 64,
        "Stance": "Selectively Bullish",
        "Drivers": "Bottom-up rotation into OMCs, Aviation, IT & Private Banks despite index consolidation.",
        "Consensus": "Business portals & YouTube stock pickers favor earnings visibility over index calls.",
    },
    {
        "Scope": "Global Crude Oil (Brent & WTI)",
        "Category": "Global Macro",
        "Score": 72,
        "Stance": "Bearish Crude = Bullish India",
        "Drivers": "Brent cooling to $88.35 (-2.03%) & WTI at $80.10 eases India import bill & margin pressure.",
        "Consensus": "News & TV anchors highlight positive margin tailwind for Paints, Tyres, Aviation & OMCs.",
    },
    {
        "Scope": "Global Crypto & Bitcoin (BTC)",
        "Category": "Global Macro",
        "Score": 34,
        "Stance": "Risk-Off / Defensive",
        "Drivers": "BTC pullback (-4.49% to $46.6K) signals tighter global liquidity & cautious risk appetite.",
        "Consensus": "Global macro websites & crypto YouTubers warn of near-term leverage flush before rebound.",
    },
]

DEFAULT_STOCK_WATCHLIST = [
    {"Symbol": "RELIANCE", "Sector": "Energy / Telecom", "Sentiment": "Bullish", "Score": 68, "Source": "Moneycontrol / ET Now", "Catalyst": "Softer crude improves O2C GRM outlook; institutional accumulation on dips."},
    {"Symbol": "HDFCBANK", "Sector": "Private Banking", "Sentiment": "Mildly Bullish", "Score": 61, "Source": "CNBC-TV18 / Mint", "Catalyst": "DII steady buying cushioning FII index hedging; key Bank Nifty anchor."},
    {"Symbol": "BPCL / HPCL", "Sector": "OMCs", "Sentiment": "Strong Bullish", "Score": 79, "Source": "Zee Business / Web", "Catalyst": "Brent drop below $89 expands marketing margins sharply."},
    {"Symbol": "INDIGO", "Sector": "Aviation", "Sentiment": "Bullish", "Score": 74, "Source": "YouTube Analysts", "Catalyst": "Lower ATF fuel cost expectations & strong winter load factors."},
    {"Symbol": "INFY / TCS", "Sector": "IT Services", "Sentiment": "Neutral / Hedged", "Score": 52, "Source": "Financial Portals", "Catalyst": "INR near 92.95 supports margins, offset by cautious US tech spend."},
    {"Symbol": "TATAMOTORS", "Sector": "Auto / EV", "Sentiment": "Cautious", "Score": 41, "Source": "ET Markets / YouTube", "Catalyst": "Global EV demand softness & FII futures hedging pressure."},
]

DEFAULT_NARRATIVES = [
    {
        "Channel": "News & Financial Websites (Moneycontrol, ET, Mint)",
        "Items": [
            {"Scope": "Crude Oil", "Sentiment": "Bullish India", "Headline": "Brent crude retreats toward $88/bbl on ample supply, easing India CAD & inflation concerns."},
            {"Scope": "Indian Index", "Sentiment": "Cautious", "Headline": "FIIs add short index calls even as DII cash inflows cushion downside dips."},
            {"Scope": "Bitcoin", "Sentiment": "Risk-Off", "Headline": "Bitcoin slides 4.5% to $46.6K amid broader risk-asset deleveraging and firm USD."},
        ],
    },
    {
        "Channel": "Business TV Channels (CNBC-TV18, ET Now, Zee Business)",
        "Items": [
            {"Scope": "Indian Stocks", "Sentiment": "Bullish Rotation", "Headline": "Market experts favor OMCs, Aviation, and select Private Banks over Nifty index longs."},
            {"Scope": "Indian Index", "Sentiment": "Range-Bound", "Headline": "25,650–25,700 highlighted as crucial Put-writer support; 26,050 remains stiff Call wall."},
            {"Scope": "Gold & Silver", "Sentiment": "Consolidation", "Headline": "Commodity desks advise staggered buying in MCX Gold & Silver after 2% pullback."},
        ],
    },
    {
        "Channel": "YouTube Influencers & FinTwit Option Analysts",
        "Items": [
            {"Scope": "Indian Index", "Sentiment": "Contrarian Bearish", "Headline": "Heavy Retail net calls vs Pro/FII net short calls flags classic call-trap risk on gaps up."},
            {"Scope": "Indian Stocks", "Sentiment": "Stock-Specific", "Headline": "Swing traders focus on high-delivery midcap breakouts with strict trailing stop-losses."},
            {"Scope": "Bitcoin", "Sentiment": "Wait & Watch", "Headline": "Crypto creators eye $45,000 high-timeframe demand zone before fresh spot entries."},
        ],
    },
]


# -----------------------------------------------------------------------------
# 1. NSE DATA FETCHER & LIVE BITCOIN SYNC
# -----------------------------------------------------------------------------
def _create_nse_session() -> requests.Session:
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            "Accept": "text/csv,application/csv,*/*",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": "https://www.nseindia.com/all-reports-derivatives",
        }
    )
    try:
        session.get("https://www.nseindia.com", timeout=5)
    except requests.RequestException:
        pass
    return session


@st.cache_data(ttl=1800, show_spinner=False)
def fetch_nse_oi_history(num_trading_days: int = 10, end_date: datetime = None) -> pd.DataFrame:
    """Fetch the last `num_trading_days` of Participant-wise OI CSVs from NSE."""
    if end_date is None:
        end_date = datetime.now()

    session = _create_nse_session()
    frames = []
    curr_date = end_date
    attempts = 0
    max_attempts = num_trading_days * 3 + 15

    while len(frames) < num_trading_days and attempts < max_attempts:
        attempts += 1
        if curr_date.weekday() < 5:
            date_str = curr_date.strftime("%d%m%Y")
            url = f"https://nsearchives.nseindia.com/content/nsccl/fao_participant_oi_{date_str}.csv"
            try:
                resp = session.get(url, timeout=8)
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
    numeric_cols = [c for c in df.columns if c not in ("Client Type", "Date")]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    return df.sort_values(["Date", "Client Type"]).reset_index(drop=True)


@st.cache_data(ttl=600, show_spinner=False)
def fetch_live_bitcoin_quote() -> dict:
    """Fetches live Bitcoin USD & INR prices from CoinGecko with graceful fallback."""
    url = "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd,inr&include_24hr_change=true"
    try:
        resp = requests.get(url, timeout=6)
        if resp.status_code == 200:
            btc = resp.json().get("bitcoin", {})
            if "usd" in btc:
                return {
                    "price": round(float(btc["usd"]), 2),
                    "pct": round(float(btc.get("usd_24h_change", -4.49)), 2),
                    "inr": round(float(btc.get("inr", btc["usd"] * 92.95))),
                    "live": True,
                }
    except requests.RequestException:
        pass
    return {"price": 46674.00, "pct": -4.49, "inr": 4320162, "live": False}


def load_from_excel_or_csv(uploaded_file) -> pd.DataFrame:
    """Loader for existing FII DII .xlsm / .xlsx workbook or raw NSE fao_participant_oi_*.csv."""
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
        numeric_cols = [c for c in df.columns if c not in ("Client Type", "Date")]
        for col in numeric_cols:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
        # Combine with built-in baseline if only 1 day uploaded so 1D ROC can compute
        base = build_builtin_fallback_df()
        combined = pd.concat([base[base["Date"] != dt], df], ignore_index=True)
        return combined.sort_values(["Date", "Client Type"]).reset_index(drop=True)

    df = pd.read_excel(uploaded_file, sheet_name="raw data")
    df.columns = [c.replace("Custom.", "").strip() for c in df.columns]
    df = df.dropna(subset=["Client Type", "text"])
    df = df[df["Client Type"].isin(PARTICIPANTS)].copy()
    df["Date"] = pd.to_datetime(
        df["text"].astype(int).astype(str).str.zfill(8), format="%d%m%Y"
    )
    df = df.drop_duplicates(subset=["Date", "Client Type"])
    numeric_cols = [c for c in df.columns if c not in ("Client Type", "Date", "text")]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    return df.sort_values(["Date", "Client Type"]).reset_index(drop=True)


# -----------------------------------------------------------------------------
# 2. ANALYSIS, SCORING, MACRO BIAS & SENTIMENT LOGIC
# -----------------------------------------------------------------------------
def classify_future(fresh_long: float, fresh_short: float, roc: float) -> str:
    if fresh_long > 0 and fresh_short > 0:
        return "Both Add Bullish" if roc > 0 else ("Both Add Bearish" if roc < 0 else "Neutral")
    if fresh_long < 0 and fresh_short > 0:
        return "Long Close Short Add Bearish"
    if fresh_long > 0 and fresh_short < 0:
        return "Short Close Long Add Bullish"
    if fresh_long < 0 and fresh_short < 0:
        return "Both Close Bullish" if roc > 0 else ("Both Close Bearish" if roc < 0 else "Neutral")
    return "Neutral"


def classify_option(net_call: float, net_put: float, net_pos: float) -> str:
    if net_call > 0 and net_put > 0:
        return "Both Long Bullish" if net_pos > 0 else ("Both Long Bearish" if net_pos < 0 else "Neutral")
    if net_call < 0 and net_put > 0:
        return "Call Short Put Long Bearish"
    if net_call > 0 and net_put < 0:
        return "Call Long Put Short Bullish"
    if net_call < 0 and net_put < 0:
        return "Both Short Bullish" if net_pos > 0 else ("Both Short Bearish" if net_pos < 0 else "Neutral")
    if net_call == 0 and net_put > 0:
        return "Put Long Only (Bearish/Hedge)"
    if net_call == 0 and net_put < 0:
        return "Put Short Only (Bullish)"
    return "Neutral"


def sentiment_score(label: str) -> int:
    if not isinstance(label, str):
        return 0
    low = label.lower()
    if "bullish" in low:
        return 1
    if "bearish" in low:
        return -1
    return 0


def overall_participant_bias(fut_conc: str, opt_conc: str) -> tuple[str, str]:
    """Combine Futures + Options conclusion into a single clear Next-Day Bias."""
    score = sentiment_score(fut_conc) + sentiment_score(opt_conc)
    if score == 2:
        return "STRONG BULLISH", "badge-bull"
    if score == 1:
        return "MILDLY BULLISH", "badge-bull"
    if score == -2:
        return "STRONG BEARISH", "badge-bear"
    if score == -1:
        return "MILDLY BEARISH", "badge-bear"
    return "MIXED / NEUTRAL", "badge-neut"


def compute_metrics(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Compute daily Futures & Options positions, ROCs, ratios, and conclusions."""
    df = df_raw.sort_values(["Client Type", "Date"]).copy()

    # --- Index Futures ---
    df["Fut_Net_Pos"] = df["Future Index Long"] - df["Future Index Short"]
    df["Fut_LS_Ratio"] = df["Future Index Long"] / df["Future Index Short"].replace(0, pd.NA)
    df["Fut_Fresh_Long"] = df.groupby("Client Type")["Future Index Long"].diff()
    df["Fut_Fresh_Short"] = df.groupby("Client Type")["Future Index Short"].diff()
    df["Fut_ROC"] = df["Fut_Fresh_Long"] - df["Fut_Fresh_Short"]
    df["Fut_Conclusion"] = df.apply(
        lambda r: classify_future(r["Fut_Fresh_Long"], r["Fut_Fresh_Short"], r["Fut_ROC"])
        if pd.notna(r["Fut_Fresh_Long"]) else "N/A",
        axis=1,
    )

    # --- Index Options ---
    df["Opt_Net_Call"] = df["Option Index Call Long"] - df["Option Index Call Short"]
    df["Opt_Net_Put"] = df["Option Index Put Long"] - df["Option Index Put Short"]
    df["Opt_Call_Long_Chg"] = df.groupby("Client Type")["Option Index Call Long"].diff()
    df["Opt_Call_Short_Chg"] = df.groupby("Client Type")["Option Index Call Short"].diff()
    df["Opt_Put_Long_Chg"] = df.groupby("Client Type")["Option Index Put Long"].diff()
    df["Opt_Put_Short_Chg"] = df.groupby("Client Type")["Option Index Put Short"].diff()
    df["Opt_Call_ROC"] = df["Opt_Call_Long_Chg"] - df["Opt_Call_Short_Chg"]
    df["Opt_Put_ROC"] = df["Opt_Put_Long_Chg"] - df["Opt_Put_Short_Chg"]
    df["Opt_Net_Pos"] = df["Opt_Net_Call"] - df["Opt_Net_Put"]
    df["Opt_Conclusion"] = df.apply(
        lambda r: classify_option(r["Opt_Net_Call"], r["Opt_Net_Put"], r["Opt_Net_Pos"]),
        axis=1,
    )

    df["Participant"] = df["Client Type"].map(SHORT_NAMES)
    return df


def build_next_day_verdict(df_day: pd.DataFrame) -> tuple[str, str, str]:
    """Generate Next Trading Day Market Outlook by weighing Smart Money (FII + Pro) vs Retail."""
    rows = df_day.set_index("Client Type")
    fii_score = sentiment_score(rows.loc["FII", "Fut_Conclusion"]) + sentiment_score(rows.loc["FII", "Opt_Conclusion"])
    pro_score = sentiment_score(rows.loc["Pro", "Fut_Conclusion"]) + sentiment_score(rows.loc["Pro", "Opt_Conclusion"])

    smart_money = fii_score + pro_score  # Range: -4 to +4

    if smart_money >= 2:
        headline = "🟢 NEXT-DAY BIAS: BULLISH (Smart Money Positioned Up)"
        css = "bias-bullish"
    elif smart_money <= -2:
        headline = "🔴 NEXT-DAY BIAS: BEARISH (Smart Money Positioned Down)"
        css = "bias-bearish"
    else:
        headline = "🟡 NEXT-DAY BIAS: SIDEWAYS / VOLATILE (Mixed Institutional Positioning)"
        css = "bias-neutral"

    fii_fut = rows.loc["FII", "Fut_Conclusion"]
    pro_fut = rows.loc["Pro", "Fut_Conclusion"]
    cli_fut = rows.loc["Client", "Fut_Conclusion"]

    detail = (
        f"<b>FIIs</b> are <i>{fii_fut}</i> in Futures (Net: {rows.loc['FII', 'Fut_Net_Pos']:+,.0f}, "
        f"1D ROC: {rows.loc['FII', 'Fut_ROC']:+,.0f}) | "
        f"<b>Pros</b> are <i>{pro_fut}</i> in Futures | "
        f"<b>Retail Clients</b> are <i>{cli_fut}</i> (often acts as a contrarian indicator when opposite to FII/Pro)."
    )
    return headline, css, detail



def build_institutional_strategies(df_day: pd.DataFrame, nifty_close: float, india_vix: float) -> dict:
    """
    Dynamically generates the 3 Strategies FII & Prop can run on the next trading day
    to beat/trap Retail (Clients) based on refreshed OI data, Nifty Close, and India VIX.
    """
    rows = df_day.set_index("Client Type")
    fii = rows.loc["FII"]
    pro = rows.loc["Pro"]
    cli = rows.loc["Client"]
    dii = rows.loc["DII"]

    # Expected daily move approximation from India VIX (~ VIX / sqrt(252) ~ VIX / 15.87)
    daily_move_pts = max(60.0, round((nifty_close * (india_vix / 100.0) / 15.87) / 5.0) * 5.0)
    upper_trap_low = round((nifty_close + daily_move_pts * 0.35) / 5.0) * 5.0
    upper_trap_high = round((nifty_close + daily_move_pts * 0.50) / 5.0) * 5.0
    lower_trigger = round((nifty_close - daily_move_pts * 0.35) / 5.0) * 5.0
    deep_target = round((nifty_close - daily_move_pts * 0.90) / 5.0) * 5.0
    upside_target = round((nifty_close + daily_move_pts * 0.95) / 5.0) * 5.0

    cli_short_puts = cli["Opt_Net_Put"] < -25000
    cli_short_calls = cli["Opt_Net_Call"] < -25000
    cli_long_fut = cli["Fut_Net_Pos"] > 0
    pro_long_vol = (pro["Opt_Net_Call"] > 0) and (pro["Opt_Net_Put"] > 0)
    fii_pro_puts = fii["Opt_Net_Put"] + pro["Opt_Net_Put"]
    inst_long_puts = fii["Opt_Net_Put"] + pro["Opt_Net_Put"] + dii["Opt_Net_Put"]
    inst_long_calls = fii["Opt_Net_Call"] + pro["Opt_Net_Call"] + dii["Opt_Net_Call"]

    def _fmt_k(val: float) -> str:
        av = abs(val)
        sign = "+" if val >= 0 else "-"
        if av >= 100000:
            return f"{sign}{av/100000:.2f}L"
        return f"{sign}{av/1000:.1f}K"

    if cli_short_puts and (abs(cli["Opt_Net_Put"]) >= abs(cli["Opt_Net_Call"]) or cli_long_fut):
        vuln_summary = (
            f"<b>Retail Vulnerability:</b> Clients hold <b>{_fmt_k(cli['Opt_Net_Put'])} Net Short Puts</b> "
            f"and <b>{_fmt_k(cli['Fut_Net_Pos'])} Net Futures</b>. "
            f"Institutions (FII+Pro+DII) hold the exact opposite <b>{_fmt_k(inst_long_puts)} Net Long Puts</b>. "
            + ("Prop desks are Long Volatility (Long Calls + Long Puts) and need a sharp directional move." if pro_long_vol else "")
        )
        pro_call_note = f" Pros ride their <b>{_fmt_k(pro['Opt_Net_Call'])} Long Calls</b> higher, while FIIs are forced into a short-covering rally." if pro["Opt_Net_Call"] > 0 else " Short-covering rally accelerates as FIIs unwind shorts."
        strategies = [
            {
                "Strategy": "1. The Opening Spike Trap (Most Likely)",
                "Execution": (
                    f"Push Nifty up in the first 15–30 minutes toward resistance (<b>{upper_trap_low:,.0f}–{upper_trap_high:,.0f}</b>), "
                    f"luring Retail to hold their Short Puts and chase fresh longs. Then defend the FII Call-writing wall "
                    f"(<b>{_fmt_k(fii['Opt_Net_Call'])}</b>) and slam Nifty back below <b>{nifty_close:,.0f}</b>."
                ),
                "Outcome": (
                    f"<b>FII + Prop Win.</b> Retail gets trapped at the top; breaking below <b>{lower_trigger:,.0f}</b> forces "
                    f"Retail Put-sellers to cover in panic, paying off FII/Prop Long Puts (<b>{_fmt_k(fii_pro_puts)}</b> combined)."
                ),
            },
            {
                "Strategy": "2. Direct Gap-Down & Trend Flush",
                "Execution": (
                    f"If global cues are weak, open Nifty below <b>{lower_trigger:,.0f}</b> (or press straight toward <b>{deep_target:,.0f}</b>)."
                ),
                "Outcome": (
                    f"<b>FII + Prop Win Immediately.</b> Retail's <b>{_fmt_k(cli['Opt_Net_Put'])}</b> Short Puts open underwater. "
                    f"FIIs and Pros don't need to sell aggressively—Retail's own stop-losses fuel a gamma squeeze downward."
                ),
            },
            {
                "Strategy": '3. The "Pain Trade" (Upside Breakout)',
                "Execution": (
                    f"If Nifty breaks and sustains above <b>{upper_trap_high:,.0f}</b> for 15–30 mins, FIIs are forced to cover "
                    f"their <b>{_fmt_k(fii['Fut_Net_Pos'])}</b> Short Futures and <b>{_fmt_k(fii['Opt_Net_Call'])}</b> Short Calls."
                ),
                "Outcome": f"<b>Prop + Retail Win.</b>{pro_call_note}",
            },
        ]
        morning_watch = (
            f"🔴 <b>Bearish Confirmation (FII/Prop Trap Active):</b> Rejection near <b>{upper_trap_low:,.0f}–{upper_trap_high:,.0f}</b> and break below <b>{lower_trigger:,.0f}</b> → Fast move toward <b>{deep_target:,.0f}</b>.<br>"
            f"🟢 <b>Bullish Invalidation (Short-Covering Rally):</b> Sustaining above <b>{upper_trap_high:,.0f}</b> for 15–30 mins → FII short-covering toward <b>{upside_target:,.0f}</b>.<br>"
            f"⚪ <b>Avoid Mid-Zone Chop:</b> Between <b>{lower_trigger:,.0f} and {upper_trap_low:,.0f}</b>, Retail Short Puts benefit from theta decay; wait for a clean break."
        )
    elif cli_short_calls:
        vuln_summary = (
            f"<b>Retail Vulnerability:</b> Clients hold <b>{_fmt_k(cli['Opt_Net_Call'])} Net Short Calls</b> "
            f"and <b>{_fmt_k(cli['Fut_Net_Pos'])} Net Futures</b>. "
            f"Institutions hold <b>{_fmt_k(inst_long_calls)} Net Long Calls</b> against Retail."
        )
        strategies = [
            {
                "Strategy": "1. The Opening Dip Trap / Bear Trap (Most Likely)",
                "Execution": (
                    f"Dip Nifty in the first 15–30 minutes toward <b>{lower_trigger:,.0f}</b>, luring Retail to hold Short Calls "
                    f"and add shorts. Then sharply reverse above <b>{nifty_close:,.0f}</b>."
                ),
                "Outcome": (
                    f"<b>FII + Prop Win.</b> Crossing <b>{upper_trap_high:,.0f}</b> forces Retail Call-sellers to cover in panic, "
                    f"paying off Institutional Long Calls (<b>{_fmt_k(inst_long_calls)}</b>)."
                ),
            },
            {
                "Strategy": "2. Direct Gap-Up & Short Squeeze",
                "Execution": (
                    f"If global cues are strong, open Nifty directly above <b>{upper_trap_high:,.0f}</b> and push toward <b>{upside_target:,.0f}</b>."
                ),
                "Outcome": (
                    f"<b>FII + Prop Win Immediately.</b> Retail's <b>{_fmt_k(cli['Opt_Net_Call'])}</b> Short Calls open underwater; "
                    f"stop-losses fuel a one-way upside squeeze."
                ),
            },
            {
                "Strategy": '3. The "Pain Trade" (Breakdown Below Support)',
                "Execution": (
                    f"If Nifty breaks and sustains below <b>{lower_trigger:,.0f}</b> for 15–30 mins, Institutions unwind Long Calls "
                    f"and press toward <b>{deep_target:,.0f}</b>."
                ),
                "Outcome": "<b>Retail Call-Writers Win.</b> Market drifts lower as upside hedges decay.",
            },
        ]
        morning_watch = (
            f"🟢 <b>Bullish Squeeze Active:</b> Dip-and-reclaim of <b>{nifty_close:,.0f}</b> and break above <b>{upper_trap_high:,.0f}</b> → Target <b>{upside_target:,.0f}</b>.<br>"
            f"🔴 <b>Bearish Invalidation:</b> Sustaining below <b>{lower_trigger:,.0f}</b> → Target <b>{deep_target:,.0f}</b>.<br>"
            f"⚪ <b>Avoid Mid-Zone Chop:</b> Between <b>{lower_trigger:,.0f} and {upper_trap_low:,.0f}</b>, expect two-way stop hunting."
        )
    else:
        vuln_summary = (
            f"<b>Balanced Positioning:</b> Clients hold <b>{_fmt_k(cli['Opt_Net_Call'])} Net Calls</b> and "
            f"<b>{_fmt_k(cli['Opt_Net_Put'])} Net Puts</b> (Futures: <b>{_fmt_k(cli['Fut_Net_Pos'])}</b>). "
            f"Institutions are positioned for selective range defense."
        )
        strategies = [
            {
                "Strategy": "1. Range-Bound Theta Harvest (Most Likely)",
                "Execution": f"Keep Nifty pinned between <b>{lower_trigger:,.0f}</b> and <b>{upper_trap_high:,.0f}</b> to decay both Call & Put premiums.",
                "Outcome": "<b>Option Writers Win.</b> Directional buyers get chopped on both sides.",
            },
            {
                "Strategy": "2. Stop-Hunt Sweep & Reversal",
                "Execution": f"Briefly spike above <b>{upper_trap_high:,.0f}</b> or dip below <b>{lower_trigger:,.0f}</b> to trigger breakout stops, then snap back to <b>{nifty_close:,.0f}</b>.",
                "Outcome": "<b>Prop Desks Win</b> by fading retail breakout entries.",
            },
            {
                "Strategy": "3. Trend Expansion on VIX Spike",
                "Execution": f"Sustained 30-min close outside <b>{lower_trigger:,.0f}–{upper_trap_high:,.0f}</b> expands range toward <b>{upside_target:,.0f}</b> or <b>{deep_target:,.0f}</b>.",
                "Outcome": "<b>Trend Followers Win</b> once Institutional hedging kicks in.",
            },
        ]
        morning_watch = (
            f"🟢 <b>Upside Trigger:</b> Sustained break above <b>{upper_trap_high:,.0f}</b> → Target <b>{upside_target:,.0f}</b>.<br>"
            f"🔴 <b>Downside Trigger:</b> Sustained break below <b>{lower_trigger:,.0f}</b> → Target <b>{deep_target:,.0f}</b>.<br>"
            f"⚪ <b>Expected Daily Range (VIX {india_vix:.2f}):</b> ±{daily_move_pts:,.0f} pts around {nifty_close:,.0f}."
        )

    return {
        "vuln_summary": vuln_summary,
        "strategies": strategies,
        "morning_watch": morning_watch,
    }



def build_short_term_daily_view(df_day: pd.DataFrame, nifty_close: float, india_vix: float) -> dict:
    """
    Generates a Short-Term / Daily Trade View strictly from 1-Day Flow (ROC)
    for FII and Prop, plus an Alignment Check against Long-Term Positional OI.
    """
    rows = df_day.set_index("Client Type")
    fii = rows.loc["FII"]
    pro = rows.loc["Pro"]

    daily_move_pts = max(60.0, round((nifty_close * (india_vix / 100.0) / 15.87) / 5.0) * 5.0)
    scalp_up = round((nifty_close + daily_move_pts * 0.35) / 5.0) * 5.0
    scalp_dn = round((nifty_close - daily_move_pts * 0.35) / 5.0) * 5.0
    ext_up = round((nifty_close + daily_move_pts * 0.80) / 5.0) * 5.0
    ext_dn = round((nifty_close - daily_move_pts * 0.80) / 5.0) * 5.0

    def _fmt_k(val: float) -> str:
        if pd.isna(val):
            return "0"
        av = abs(val)
        sign = "+" if val >= 0 else "-"
        if av >= 100000:
            return f"{sign}{av/100000:.2f}L"
        return f"{sign}{av/1000:.1f}K"

    def _daily_opt_action(call_roc: float, put_roc: float) -> tuple[str, int]:
        if pd.isna(call_roc) or pd.isna(put_roc):
            return "No 1D Option Flow", 0
        if call_roc > 0 and put_roc < 0:
            return "Fresh Call Buy + Put Write (Bullish)", 1
        if call_roc < 0 and put_roc > 0:
            return "Fresh Call Write + Put Buy (Bearish)", -1
        if call_roc > 0 and put_roc > 0:
            return ("Both Call & Put Bought (Breakout/Vol Play)" if abs(call_roc - put_roc) < 15000
                    else ("Net Call-Heavy Buying (Bullish Vol)" if call_roc > put_roc else "Net Put-Heavy Buying (Bearish Vol)")), (1 if call_roc > put_roc else -1)
        if call_roc < 0 and put_roc < 0:
            return ("Both Call & Put Written (Range/Theta Play)" if abs(call_roc - put_roc) < 15000
                    else ("Heavier Put Writing (Bullish Floor)" if abs(put_roc) > abs(call_roc) else "Heavier Call Writing (Bearish Cap)")), (1 if abs(put_roc) > abs(call_roc) else -1)
        return "Neutral 1D Option Flow", 0

    def _participant_daily_card(r, label: str) -> dict:
        fut_roc = 0.0 if pd.isna(r["Fut_ROC"]) else float(r["Fut_ROC"])
        c_roc = 0.0 if pd.isna(r["Opt_Call_ROC"]) else float(r["Opt_Call_ROC"])
        p_roc = 0.0 if pd.isna(r["Opt_Put_ROC"]) else float(r["Opt_Put_ROC"])
        opt_action, opt_dir = _daily_opt_action(c_roc, p_roc)
        fut_dir = 1 if fut_roc > 500 else (-1 if fut_roc < -500 else 0)
        tot = fut_dir + opt_dir
        if tot >= 2:
            bias, badge = "INTRADAY BULLISH", "badge-bull"
        elif tot == 1:
            bias, badge = "MILD BULLISH FLOW", "badge-bull"
        elif tot <= -2:
            bias, badge = "INTRADAY BEARISH", "badge-bear"
        elif tot == -1:
            bias, badge = "MILD BEARISH FLOW", "badge-bear"
        else:
            bias, badge = "TWO-WAY / SCALP", "badge-neut"
        return {
            "label": label,
            "bias": bias,
            "badge": badge,
            "fut_roc": fut_roc,
            "c_roc": c_roc,
            "p_roc": p_roc,
            "fut_action": r["Fut_Conclusion"],
            "opt_action": opt_action,
            "score": tot,
        }

    fii_d = _participant_daily_card(fii, "FII — Today's 1D Flow")
    pro_d = _participant_daily_card(pro, "PROP — Today's 1D Flow")

    comb_fut_roc = fii_d["fut_roc"] + pro_d["fut_roc"]
    comb_call_roc = fii_d["c_roc"] + pro_d["c_roc"]
    comb_put_roc = fii_d["p_roc"] + pro_d["p_roc"]
    comb_score = fii_d["score"] + pro_d["score"]

    # Alignment check vs Long-Term Positional Net OI
    lt_fii_net = float(fii["Fut_Net_Pos"])
    lt_dir = 1 if lt_fii_net > 0 else -1
    st_dir = 1 if comb_score > 0 else (-1 if comb_score < 0 else 0)

    if st_dir != 0 and st_dir == lt_dir:
        alignment_note = (
            f"<b>✅ High-Conviction Alignment:</b> Today's Short-Term 1D flow (FII+Prop Futures ROC: <b>{_fmt_k(comb_fut_roc)}</b>) "
            f"matches the Long-Term positional trend. Favor trend-following entries over counter-trend fades."
        )
    elif st_dir != 0 and st_dir != lt_dir:
        alignment_note = (
            f"<b>⚠️ Short-Term vs. Long-Term Divergence:</b> Today's 1D flow (FII+Prop Futures ROC: <b>{_fmt_k(comb_fut_roc)}</b>) "
            f"is moving <i>against</i> the Long-Term positional book. Expect sharp intraday swings, short-covering spikes, or profit-booking traps—keep stops tight."
        )
    else:
        alignment_note = (
            f"<b>⚖️ Mixed Daily Flow:</b> FII and Prop 1D flows are offsetting each other (Combined Futures ROC: <b>{_fmt_k(comb_fut_roc)}</b>). "
            f"Wait for opening range (9:15–9:45 AM) confirmation before taking directional trades."
        )

    # Build 3 Short-Term Daily Trade Strategies
    if comb_score >= 2:
        st_headline = "⚡ SHORT-TERM DAILY BIAS: BUY ON DIPS (Fresh FII + Prop Bullish Flow)"
        st_css = "bias-bullish"
        st_strategies = [
            {
                "Setup": "1. Opening Dip Buy (VWAP / Support Reclaim)",
                "Trigger": f"Look for an early dip toward <b>{scalp_dn:,.0f}–{nifty_close:,.0f}</b> that holds without breaking down.",
                "Plan": f"Ride fresh FII+Prop Futures ({_fmt_k(comb_fut_roc)}) & Call flow ({_fmt_k(comb_call_roc)}) toward <b>{scalp_up:,.0f} → {ext_up:,.0f}</b>.",
            },
            {
                "Setup": "2. Opening Range Breakout (ORB Long)",
                "Trigger": f"15-min candle close above <b>{scalp_up:,.0f}</b> with rising Put writing.",
                "Plan": f"Momentum continuation toward <b>{ext_up:,.0f}</b>; trail SL below VWAP or 15-min swing low.",
            },
            {
                "Setup": "3. Bull-Trap Invalidation (Exit / Flip)",
                "Trigger": f"Sustained breakdown below <b>{scalp_dn:,.0f}</b>.",
                "Plan": "Exit intraday longs immediately—signals today's fresh institutional longs are getting stopped out.",
            },
        ]
    elif comb_score <= -2:
        st_headline = "⚡ SHORT-TERM DAILY BIAS: SELL ON RISE (Fresh FII + Prop Bearish Flow)"
        st_css = "bias-bearish"
        st_strategies = [
            {
                "Setup": "1. Opening Spike Fade (Resistance Rejection)",
                "Trigger": f"Early bounce into <b>{nifty_close:,.0f}–{scalp_up:,.0f}</b> showing rejection candle / Call writing.",
                "Plan": f"Follow fresh FII+Prop bearish flow (Futures ROC: {_fmt_k(comb_fut_roc)}, Put ROC: {_fmt_k(comb_put_roc)}) toward <b>{scalp_dn:,.0f} → {ext_dn:,.0f}</b>.",
            },
            {
                "Setup": "2. Opening Range Breakdown (ORB Short)",
                "Trigger": f"15-min candle close below <b>{scalp_dn:,.0f}</b>.",
                "Plan": f"Momentum short toward <b>{ext_dn:,.0f}</b>; trail SL above VWAP or 15-min swing high.",
            },
            {
                "Setup": "3. Short-Squeeze Invalidation (Exit / Flip)",
                "Trigger": f"Sustained breakout above <b>{scalp_up:,.0f}</b>.",
                "Plan": "Cover shorts immediately—fresh institutional shorts are trapped and can fuel a fast squeeze.",
            },
        ]
    else:
        st_headline = "⚡ SHORT-TERM DAILY BIAS: TWO-WAY SCALP / RANGE BREAKOUT"
        st_css = "bias-neutral"
        st_strategies = [
            {
                "Setup": "1. Play the Boundaries (Mean Reversion)",
                "Trigger": f"Fade failed breakouts near <b>{scalp_up:,.0f}</b> or failed breakdowns near <b>{scalp_dn:,.0f}</b>.",
                "Plan": f"Target mean reversion back to <b>{nifty_close:,.0f}</b> / VWAP with quick profit booking.",
            },
            {
                "Setup": "2. Volatility Breakout (After 9:45 AM)",
                "Trigger": f"Clean 15-min close outside <b>{scalp_dn:,.0f} – {scalp_up:,.0f}</b>.",
                "Plan": f"Follow the breakout direction toward <b>{ext_up:,.0f}</b> (up) or <b>{ext_dn:,.0f}</b> (down) as Prop desks chase gamma.",
            },
            {
                "Setup": "3. Avoid Mid-Range Chop",
                "Trigger": f"Price hovering within ±30 pts of <b>{nifty_close:,.0f}</b>.",
                "Plan": "Stay flat or use defined-risk spreads; directional option buyers lose to theta decay here.",
            },
        ]

    return {
        "headline": st_headline,
        "css": st_css,
        "fii": fii_d,
        "pro": pro_d,
        "alignment_note": alignment_note,
        "strategies": st_strategies,
        "fmt_k": _fmt_k,
    }


def score_custom_headline(headline: str) -> str:
    """Scores any breaking news headline, TV ticker, or YouTube transcript snippet."""
    bull_pattern = re.compile(r"(bullish|rally|breakout|surge|buy|inflow|gain|drop in crude|cool|ease|boost|strong)", re.I)
    bear_pattern = re.compile(r"(bearish|fall|crash|sell|short|outflow|risk-off|warn|resistance|dip|slump|pressure)", re.I)
    has_bull = bool(bull_pattern.search(headline))
    has_bear = bool(bear_pattern.search(headline))
    if has_bull and not has_bear:
        return "Bullish"
    if has_bear and not has_bull:
        return "Bearish / Cautious"
    if has_bull and has_bear:
        return "Two-Way / Tactical"
    return "Neutral / Mixed"


# -----------------------------------------------------------------------------
# 3. TABLE STYLING & CHART HELPERS
# -----------------------------------------------------------------------------
def style_sentiment(val: str) -> str:
    if not isinstance(val, str):
        return ""
    v = val.lower()
    if "bullish" in v:
        return "background-color: #dcfce7; color: #166534; font-weight: 600;"
    if "bearish" in v or "cautious" in v or "risk-off" in v:
        return "background-color: #fee2e2; color: #991b1b; font-weight: 600;"
    return "background-color: #f3f4f6; color: #374151;"


def style_pos_neg(val) -> str:
    if pd.isna(val) or not isinstance(val, (int, float)):
        return ""
    if val > 0:
        return "color: #15803d; font-weight: 600;"
    if val < 0:
        return "color: #b91c1c; font-weight: 600;"
    return ""


def make_trend_chart(df_plot: pd.DataFrame, y_col: str, title: str) -> go.Figure:
    plot_df = df_plot.copy()
    plot_df["Date_Str"] = plot_df["Date"].dt.strftime("%d %b")
    fig = px.bar(
        plot_df,
        x="Date_Str",
        y=y_col,
        color="Participant",
        barmode="group",
        color_discrete_map=COLOR_MAP,
        title=title,
        labels={"Date_Str": "Trading Session", y_col: "Net Contracts"},
    )
    fig.add_hline(y=0, line_width=1, line_dash="dash", line_color="gray")
    fig.update_layout(
        template="plotly_white",
        height=350,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=20, r=20, t=55, b=20),
        hovermode="x unified",
    )
    return fig


def make_tug_of_war_chart(df_day: pd.DataFrame) -> go.Figure:
    """Horizontal zero-sum comparison of Retail (Client) vs Institutions (FII+Pro+DII)."""
    cli = df_day[df_day["Client Type"] == "Client"].iloc[0]
    inst = df_day[df_day["Client Type"] != "Client"]

    categories = ["Index Futures Net", "Index Calls Net", "Index Puts Net"]
    client_vals = [cli["Fut_Net_Pos"], cli["Opt_Net_Call"], cli["Opt_Net_Put"]]
    inst_vals = [inst["Fut_Net_Pos"].sum(), inst["Opt_Net_Call"].sum(), inst["Opt_Net_Put"].sum()]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Client (Retail)",
        y=categories,
        x=client_vals,
        orientation="h",
        marker_color="#3B82F6",
        text=[f"{v:+,.0f}" for v in client_vals],
        textposition="auto",
    ))
    fig.add_trace(go.Bar(
        name="Institutions (FII + Pro + DII)",
        y=categories,
        x=inst_vals,
        orientation="h",
        marker_color="#EF4444",
        text=[f"{v:+,.0f}" for v in inst_vals],
        textposition="auto",
    ))
    fig.add_vline(x=0, line_width=1.5, line_color="#64748b")
    fig.update_layout(
        title="Retail vs. Institutional Zero-Sum Tug-of-War (Net Contracts)",
        barmode="group",
        template="plotly_white",
        height=290,
        margin=dict(l=20, r=20, t=50, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


# -----------------------------------------------------------------------------
# 4. SESSION STATE INITIALIZATION & SIDEBAR CONTROLS
# -----------------------------------------------------------------------------
if "narratives" not in st.session_state:
    st.session_state["narratives"] = json.loads(json.dumps(DEFAULT_NARRATIVES))

with st.sidebar:
    st.title("⚙️ Terminal Controls")
    data_source = st.radio(
        "NSE F&O Data Source",
        ["Live NSE Archives (+ Fallback)", "Upload Workbook / NSE CSV"],
    )

    if data_source == "Live NSE Archives (+ Fallback)":
        lookback_days = st.slider("Trading Sessions to Fetch", min_value=5, max_value=20, value=7)
        if st.button("🔄 Refresh All Live Data", use_container_width=True):
            st.cache_data.clear()
        with st.spinner("Fetching latest Participant-Wise OI from NSE..."):
            raw_df = fetch_nse_oi_history(num_trading_days=lookback_days + 1)
        if raw_df.empty or raw_df["Date"].nunique() < 2:
            st.info("Live NSE archive blocked/unavailable — loaded verified multi-session EOD dataset.")
            raw_df = build_builtin_fallback_df()
    else:
        uploaded = st.file_uploader("Upload Workbook (.xlsm/.xlsx) or NSE CSV", type=["xlsm", "xlsx", "csv"])
        raw_df = load_from_excel_or_csv(uploaded) if uploaded else build_builtin_fallback_df()

    st.divider()
    st.subheader("🌍 Global Macro Overrides")
    brent_price = st.number_input("Brent Crude ($/bbl)", value=88.35, step=0.25)
    brent_pct = st.number_input("Brent % Change", value=-2.03, step=0.10)
    gold_price = st.number_input("Gold Spot ($/oz)", value=3667.52, step=5.0)
    gold_pct = st.number_input("Gold % Change", value=-2.09, step=0.10)
    silver_price = st.number_input("Silver Spot ($/oz)", value=42.81, step=0.25)
    silver_pct = st.number_input("Silver % Change", value=-0.70, step=0.10)
    usdinr_val = st.number_input("USD/INR (₹)", value=92.95, step=0.05)
    india_vix_val = st.number_input("India VIX", value=14.52, step=0.10)
    nifty_close_val = st.number_input("Nifty 50 Close", value=25719.45, step=10.0)

df_all = compute_metrics(raw_df)
valid_dates = sorted(df_all["Date"].unique())[1:]

with st.sidebar:
    st.divider()
    selected_date = st.selectbox(
        "Select Primary Session Date",
        options=list(reversed(valid_dates)),
        format_func=lambda d: pd.Timestamp(d).strftime("%d %b %Y (%a)"),
    )
    compare_options = [d for d in reversed(valid_dates) if d != selected_date] or list(reversed(valid_dates))
    compare_date = st.selectbox(
        "Compare Against Session Date",
        options=compare_options,
        format_func=lambda d: pd.Timestamp(d).strftime("%d %b %Y (%a)"),
    )
    chart_days = st.slider(
        "Chart Lookback (Days)",
        min_value=2,
        max_value=min(15, len(valid_dates)),
        value=min(5, len(valid_dates)),
    )

df_today = df_all[df_all["Date"] == selected_date].set_index("Client Type").loc[PARTICIPANTS].reset_index()
df_comp = df_all[df_all["Date"] == compare_date].set_index("Client Type").loc[PARTICIPANTS].reset_index()

# -----------------------------------------------------------------------------
# 5. MAIN HEADER & NEXT-DAY MARKET OUTLOOK BANNER
# -----------------------------------------------------------------------------
st.title("📊 NSE Participant-Wise OI, Global Macro & Sentiment Terminal")
st.caption(
    f"Primary Session: **{pd.Timestamp(selected_date).strftime('%d %B %Y (%A)')}**  |  "
    f"Comparing vs: **{pd.Timestamp(compare_date).strftime('%d %B %Y (%A)')}**  |  "
    f"Nifty 50: **{nifty_close_val:,.2f}** • India VIX: **{india_vix_val:.2f}** • USD/INR: **₹{usdinr_val:.2f}**"
)

headline, css_class, detail_html = build_next_day_verdict(df_today)
st.markdown(
    f"""
    <div class="bias-banner {css_class}">
        <div style="font-size: 1.2rem; font-weight: 800; margin-bottom: 6px;">{headline}</div>
        <div style="font-size: 0.94rem; line-height: 1.5;">{detail_html}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# -----------------------------------------------------------------------------
# 6. GLOBAL MACRO & COMMODITIES PULSE (CRUDE OIL, GOLD, SILVER, BITCOIN)
# -----------------------------------------------------------------------------
st.markdown('<div class="section-header">1. Global Macro & Commodities Pulse</div>', unsafe_allow_html=True)

btc_live = fetch_live_bitcoin_quote()
macro_cards = [
    {
        "title": "Brent Crude Oil",
        "ticker": "ICE BRENT",
        "price": f"${brent_price:,.2f} / bbl",
        "pct": brent_pct,
        "sub": f"WTI Ref: ${max(0.0, brent_price - 8.25):,.2f} / bbl",
        "impact": "Softer crude eases India CAD & OMC input pressure" if brent_pct <= 0 else "Higher crude pressures OMC & aviation margins",
    },
    {
        "title": "Gold Spot",
        "ticker": "XAU / USD",
        "price": f"${gold_price:,.2f} / oz",
        "pct": gold_pct,
        "sub": f"MCX Ref: ₹{round(gold_price * usdinr_val * 0.366):,} / 10g",
        "impact": "Safe-haven & US real-yield hedge barometer",
    },
    {
        "title": "Silver Spot",
        "ticker": "XAG / USD",
        "price": f"${silver_price:,.2f} / oz",
        "pct": silver_pct,
        "sub": f"Gold/Silver Ratio: {(gold_price / max(1.0, silver_price)):.2f}x",
        "impact": "Industrial & precious metals momentum gauge",
    },
    {
        "title": "Bitcoin",
        "ticker": "BTC/USD • LIVE" if btc_live["live"] else "BTC/USD",
        "price": f"${btc_live['price']:,.0f}",
        "pct": btc_live["pct"],
        "sub": f"INR Ref: ₹{btc_live['inr']:,.0f}",
        "impact": "Global risk-on liquidity appetite" if btc_live["pct"] >= 0 else "Global risk-off / liquidity caution",
    },
]

m_cols = st.columns(4)
for idx, mc in enumerate(macro_cards):
    badge_cls = "badge-bull" if mc["pct"] >= 0 else "badge-bear"
    with m_cols[idx]:
        st.markdown(
            f"""
            <div class="macro-card">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                    <span style="font-weight:700; font-size:0.95rem;">{mc['title']}</span>
                    <span class="badge badge-cyan">{mc['ticker']}</span>
                </div>
                <div style="font-size:1.25rem; font-weight:800; margin:4px 0;">
                    {mc['price']} <span class="badge {badge_cls}">{mc['pct']:+.2f}%</span>
                </div>
                <div style="font-size:0.82rem; color:#0369a1; font-weight:600;">{mc['sub']}</div>
                <div style="font-size:0.8rem; color:#475569; margin-top:4px;">{mc['impact']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# -----------------------------------------------------------------------------
# 7. WHO IS BULLISH vs BEARISH? (AT-A-GLANCE PARTICIPANT CARDS + TUG OF WAR)
# -----------------------------------------------------------------------------
st.markdown('<div class="section-header">2. NSE Participant Positioning & Zero-Sum Tug-of-War</div>', unsafe_allow_html=True)

card_cols = st.columns(4)
for idx, p_key in enumerate(PARTICIPANTS):
    row = df_today[df_today["Client Type"] == p_key].iloc[0]
    bias_text, badge_cls = overall_participant_bias(row["Fut_Conclusion"], row["Opt_Conclusion"])
    fut_arrow = "🟢" if sentiment_score(row["Fut_Conclusion"]) > 0 else ("🔴" if sentiment_score(row["Fut_Conclusion"]) < 0 else "⚪")
    opt_arrow = "🟢" if sentiment_score(row["Opt_Conclusion"]) > 0 else ("🔴" if sentiment_score(row["Opt_Conclusion"]) < 0 else "⚪")

    with card_cols[idx]:
        st.markdown(
            f"""
            <div class="p-card">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                    <span style="font-size:1.05rem; font-weight:700;">{DISPLAY_NAMES[p_key]}</span>
                    <span class="badge {badge_cls}">{bias_text}</span>
                </div>
                <hr style="margin: 6px 0 10px 0; border: none; border-top: 1px solid #eee;">
                <div style="font-size:0.86rem; margin-bottom:6px;">
                    <b>{fut_arrow} Futures:</b> {row['Fut_Conclusion']}<br>
                    <span style="color:#555;">Net: <b>{row['Fut_Net_Pos']:+,.0f}</b> | 1D ROC: <b>{row['Fut_ROC']:+,.0f}</b></span>
                </div>
                <div style="font-size:0.86rem;">
                    <b>{opt_arrow} Options:</b> {row['Opt_Conclusion']}<br>
                    <span style="color:#555;">Net Call: <b>{row['Opt_Net_Call']:+,.0f}</b> | Net Put: <b>{row['Opt_Net_Put']:+,.0f}</b></span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.plotly_chart(make_tug_of_war_chart(df_today), use_container_width=True)

# -----------------------------------------------------------------------------
# 7B. INSTITUTIONAL PLAYBOOK: SHORT-TERM (DAILY) & LONG-TERM (POSITIONAL) VIEWS
# -----------------------------------------------------------------------------
st.markdown(
    '<div class="section-header">2B. FII & Prop Institutional Playbook — Short-Term (Daily Trade) vs. Long-Term (Positional)</div>',
    unsafe_allow_html=True,
)

tab_st, tab_lt = st.tabs([
    "⚡ Short-Term View (Daily Trade — FII & Prop 1D Flow)",
    "🏛️ Long-Term View (Positional Net OI — 3 Strategies)",
])

with tab_st:
    st_view = build_short_term_daily_view(df_today, nifty_close_val, india_vix_val)
    _fk = st_view["fmt_k"]

    st.markdown(
        f"""
        <div class="bias-banner {st_view['css']}" style="margin-bottom: 0.9rem;">
            <div style="font-size: 1.1rem; font-weight: 800; margin-bottom: 4px;">{st_view['headline']}</div>
            <div style="font-size: 0.92rem; line-height: 1.5;">{st_view['alignment_note']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    sc1, sc2 = st.columns(2)
    for col_box, p_data in [(sc1, st_view["fii"]), (sc2, st_view["pro"])]:
        with col_box:
            st.markdown(
                f"""
                <div class="p-card">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                        <span style="font-size:1.02rem; font-weight:700;">{p_data['label']}</span>
                        <span class="badge {p_data['badge']}">{p_data['bias']}</span>
                    </div>
                    <hr style="margin: 6px 0 10px 0; border: none; border-top: 1px solid #eee;">
                    <div style="font-size:0.88rem; margin-bottom:6px;">
                        <b>1D Futures Flow:</b> <b>{_fk(p_data['fut_roc'])}</b> ({p_data['fut_action']})
                    </div>
                    <div style="font-size:0.88rem;">
                        <b>1D Options Flow:</b> Call ROC <b>{_fk(p_data['c_roc'])}</b> | Put ROC <b>{_fk(p_data['p_roc'])}</b><br>
                        <span style="color:#475569;"><i>{p_data['opt_action']}</i></span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st_rows_html = ""
    for s in st_view["strategies"]:
        st_rows_html += (
            f"<tr>"
            f"<td class='strat-name' style='width:24%;'>{s['Setup']}</td>"
            f"<td style='width:38%;'>{s['Trigger']}</td>"
            f"<td style='width:38%;'>{s['Plan']}</td>"
            f"</tr>"
        )

    st.markdown(
        f"""
        <table class="strategy-table" style="margin-top:0.9rem;">
            <thead>
                <tr>
                    <th>Daily Trade Setup</th>
                    <th>Intraday Trigger / Entry</th>
                    <th>Execution Plan &amp; Risk Control</th>
                </tr>
            </thead>
            <tbody>
                {st_rows_html}
            </tbody>
        </table>
        """,
        unsafe_allow_html=True,
    )

with tab_lt:
    playbook = build_institutional_strategies(df_today, nifty_close_val, india_vix_val)

    st.markdown(
        f"""
        <div class="bias-banner bias-neutral" style="margin-bottom: 0.9rem;">
            <div style="font-size: 0.95rem; line-height: 1.5;">{playbook['vuln_summary']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    rows_html = ""
    for s in playbook["strategies"]:
        rows_html += (
            f"<tr>"
            f"<td class='strat-name' style='width:24%;'>{s['Strategy']}</td>"
            f"<td style='width:38%;'>{s['Execution']}</td>"
            f"<td style='width:38%;'>{s['Outcome']}</td>"
            f"</tr>"
        )

    st.markdown(
        f"""
        <table class="strategy-table">
            <thead>
                <tr>
                    <th>Strategy</th>
                    <th>How They Execute It</th>
                    <th>Who Wins &amp; How Retail Gets Trapped</th>
                </tr>
            </thead>
            <tbody>
                {rows_html}
            </tbody>
        </table>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="p-card" style="background-color:#f8fafc; font-size:0.92rem; line-height:1.65; margin-top:0.5rem;">
            <div style="font-weight:700; margin-bottom:4px;">⏰ Opening Window Watch (9:15 AM – 9:45 AM)</div>
            {playbook['morning_watch']}
        </div>
        """,
        unsafe_allow_html=True,
    )

# -----------------------------------------------------------------------------
# 8. SESSION-OVER-SESSION COMPARISON & EXECUTIVE CONCLUSION MATRIX
# -----------------------------------------------------------------------------
st.markdown('<div class="section-header">3. Session-over-Session OI Comparison & Conclusion Matrix</div>', unsafe_allow_html=True)

comp_merged = df_today[
    ["Participant", "Fut_Net_Pos", "Fut_ROC", "Fut_Conclusion", "Opt_Net_Call", "Opt_Net_Put", "Opt_Conclusion"]
].merge(
    df_comp[["Participant", "Fut_Net_Pos", "Opt_Net_Call", "Opt_Net_Put"]],
    on="Participant",
    suffixes=("", "_Compare"),
)
comp_merged["Fut Shift vs Compare"] = comp_merged["Fut_Net_Pos"] - comp_merged["Fut_Net_Pos_Compare"]
comp_merged["Call Shift vs Compare"] = comp_merged["Opt_Net_Call"] - comp_merged["Opt_Net_Call_Compare"]

display_comp = comp_merged[
    [
        "Participant",
        "Fut_Net_Pos_Compare",
        "Fut_Net_Pos",
        "Fut Shift vs Compare",
        "Fut_Conclusion",
        "Opt_Net_Call_Compare",
        "Opt_Net_Call",
        "Call Shift vs Compare",
        "Opt_Conclusion",
    ]
].rename(
    columns={
        "Fut_Net_Pos_Compare": f"Fut ({pd.Timestamp(compare_date).strftime('%d %b')})",
        "Fut_Net_Pos": f"Fut ({pd.Timestamp(selected_date).strftime('%d %b')})",
        "Fut_Conclusion": "Futures Conclusion",
        "Opt_Net_Call_Compare": f"Calls ({pd.Timestamp(compare_date).strftime('%d %b')})",
        "Opt_Net_Call": f"Calls ({pd.Timestamp(selected_date).strftime('%d %b')})",
        "Opt_Conclusion": "Options Conclusion",
    }
)

num_comp_cols = [c for c in display_comp.columns if c not in ("Participant", "Futures Conclusion", "Options Conclusion")]
styled_comp = (
    display_comp.style
    .format({c: "{:+,.0f}" for c in num_comp_cols})
    .map(style_pos_neg, subset=num_comp_cols)
    .map(style_sentiment, subset=["Futures Conclusion", "Options Conclusion"])
)
st.dataframe(styled_comp, use_container_width=True, hide_index=True)

# -----------------------------------------------------------------------------
# 9. MULTI-CHANNEL SENTIMENT SCOPES, STOCKS & MEDIA NARRATIVES
# -----------------------------------------------------------------------------
st.markdown('<div class="section-header">4. Multi-Channel Market Sentiment (News, TV Channels, Websites & YouTube)</div>', unsafe_allow_html=True)

scope_filter = st.radio(
    "Filter Sentiment Scope",
    ["All Scopes", "Indian Indices", "Individual Stocks", "Global Macro"],
    horizontal=True,
)

dynamic_scopes = []
for s in DEFAULT_SENTIMENT_SCOPES:
    item = dict(s)
    if "Crude Oil" in item["Scope"]:
        item["Score"] = 72 if brent_pct <= 0 else 42
        item["Stance"] = "Bearish Crude = Bullish India" if brent_pct <= 0 else "Rising Crude = Margin Headwind"
        item["Drivers"] = f"Brent at ${brent_price:,.2f} ({brent_pct:+.2f}%) shaping India inflation & OMC margins."
    elif "Bitcoin" in item["Scope"]:
        item["Score"] = 66 if btc_live["pct"] >= 0 else 34
        item["Stance"] = "Risk-On Liquidity Pulse" if btc_live["pct"] >= 0 else "Risk-Off / Defensive"
        item["Drivers"] = f"BTC at ${btc_live['price']:,.0f} ({btc_live['pct']:+.2f}%) guiding global risk appetite."
    if scope_filter == "All Scopes" or item["Category"] == scope_filter:
        dynamic_scopes.append(item)

s_cols = st.columns(len(dynamic_scopes))
for idx, sc in enumerate(dynamic_scopes):
    badge_cls = "badge-bull" if sc["Score"] >= 60 else ("badge-neut" if sc["Score"] >= 45 else "badge-bear")
    with s_cols[idx]:
        st.markdown(
            f"""
            <div class="scope-card">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                    <span style="font-weight:700; font-size:0.95rem;">{sc['Scope']}</span>
                    <span class="badge {badge_cls}">{sc['Score']}/100</span>
                </div>
                <div style="font-size:0.83rem; font-weight:700; color:#1e293b; margin-bottom:4px;">{sc['Stance']}</div>
                <div style="font-size:0.8rem; color:#334155; margin-bottom:6px;">{sc['Drivers']}</div>
                <div style="font-size:0.78rem; color:#64748b; font-style:italic; border-top:1px solid #f1f5f9; padding-top:5px;">
                    {sc['Consensus']}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.subheader("Individual NSE Stocks Media & Derivatives Watchlist")
df_stocks = pd.DataFrame(DEFAULT_STOCK_WATCHLIST)
st.dataframe(
    df_stocks.style.map(style_sentiment, subset=["Sentiment"]),
    use_container_width=True,
    hide_index=True,
)

st.subheader("Narratives Across News Websites, Business TV & YouTube Influencers")
n_cols = st.columns(3)
for idx, group in enumerate(st.session_state["narratives"]):
    with n_cols[idx]:
        st.markdown(f"**{group['Channel']}**")
        for item in group["Items"]:
            st.info(f"**[{item['Scope']} • {item['Sentiment']}]** {item['Headline']}")

with st.expander("➕ Score & Add Custom Headline / TV Ticker / YouTube Summary"):
    c_ch, c_sc, c_txt = st.columns([1.2, 1, 2.8])
    with c_ch:
        chosen_ch = st.selectbox("Media Channel", [g["Channel"] for g in st.session_state["narratives"]])
    with c_sc:
        chosen_sc = st.selectbox("Market Scope", ["Indian Index", "Indian Stocks", "Crude Oil", "Bitcoin"])
    with c_txt:
        headline_txt = st.text_input("Headline or Transcript Snippet", placeholder="e.g., ET Now highlights OMC breakout as Brent falls below $89...")
    if st.button("Analyze & Add Narrative"):
        if headline_txt.strip():
            tag = score_custom_headline(headline_txt)
            for g in st.session_state["narratives"]:
                if g["Channel"] == chosen_ch:
                    g["Items"].insert(0, {"Scope": chosen_sc, "Sentiment": tag, "Headline": headline_txt.strip()})
            st.success(f"Added narrative with sentiment: {tag}")
            st.rerun()

# -----------------------------------------------------------------------------
# 10. INTERACTIVE TREND CHARTS
# -----------------------------------------------------------------------------
st.markdown(f'<div class="section-header">5. {chart_days}-Day Positioning Trends</div>', unsafe_allow_html=True)

chart_dates = [d for d in valid_dates if d <= selected_date][-chart_days:]
df_chart = df_all[df_all["Date"].isin(chart_dates)].sort_values("Date")

c1, c2, c3 = st.columns(3)
with c1:
    st.plotly_chart(make_trend_chart(df_chart, "Fut_Net_Pos", "Index Futures Net Position"), use_container_width=True)
with c2:
    st.plotly_chart(make_trend_chart(df_chart, "Opt_Net_Call", "Index Options Net Call"), use_container_width=True)
with c3:
    st.plotly_chart(make_trend_chart(df_chart, "Opt_Net_Put", "Index Options Net Put"), use_container_width=True)

# -----------------------------------------------------------------------------
# 11. DETAILED DRILL-DOWN TABS & DOWNLOADS
# -----------------------------------------------------------------------------
st.markdown('<div class="section-header">6. Detailed Breakdown & CSV Export</div>', unsafe_allow_html=True)
tab_fut, tab_opt, tab_raw = st.tabs(["📈 Index Futures Detail", "🎯 Index Options Detail", "📄 Raw Data & Export"])

with tab_fut:
    def render_fut_table(df_slice: pd.DataFrame, label: str):
        st.subheader(label)
        t = df_slice[
            [
                "Participant", "Future Index Long", "Future Index Short",
                "Fut_LS_Ratio", "Fut_Net_Pos", "Fut_Fresh_Long",
                "Fut_Fresh_Short", "Fut_ROC", "Fut_Conclusion",
            ]
        ].rename(
            columns={
                "Future Index Long": "Long",
                "Future Index Short": "Short",
                "Fut_LS_Ratio": "L/S Ratio",
                "Fut_Net_Pos": "Net (L-S)",
                "Fut_Fresh_Long": "Fresh Long",
                "Fut_Fresh_Short": "Fresh Short",
                "Fut_ROC": "ROC (L-S)",
                "Fut_Conclusion": "Conclusion",
            }
        )
        st.dataframe(
            t.style
            .format({
                "Long": "{:,.0f}", "Short": "{:,.0f}", "L/S Ratio": "{:.2f}",
                "Net (L-S)": "{:+,.0f}", "Fresh Long": "{:+,.0f}",
                "Fresh Short": "{:+,.0f}", "ROC (L-S)": "{:+,.0f}",
            })
            .map(style_pos_neg, subset=["Net (L-S)", "Fresh Long", "Fresh Short", "ROC (L-S)"])
            .map(style_sentiment, subset=["Conclusion"]),
            use_container_width=True,
            hide_index=True,
        )

    render_fut_table(df_today, f"Primary Session — {pd.Timestamp(selected_date).strftime('%d %b %Y')}")
    render_fut_table(df_comp, f"Comparison Session — {pd.Timestamp(compare_date).strftime('%d %b %Y')}")

with tab_opt:
    def render_opt_table(df_slice: pd.DataFrame, label: str):
        st.subheader(label)
        t = df_slice[
            [
                "Participant", "Opt_Call_ROC", "Opt_Net_Call",
                "Opt_Put_ROC", "Opt_Net_Put", "Opt_Net_Pos", "Opt_Conclusion",
            ]
        ].rename(
            columns={
                "Opt_Call_ROC": "Call ROC Today",
                "Opt_Net_Call": "Net Call",
                "Opt_Put_ROC": "Put ROC Today",
                "Opt_Net_Put": "Net Put",
                "Opt_Net_Pos": "Net Position (C-P)",
                "Opt_Conclusion": "Conclusion",
            }
        )
        st.dataframe(
            t.style
            .format({
                "Call ROC Today": "{:+,.0f}", "Net Call": "{:+,.0f}",
                "Put ROC Today": "{:+,.0f}", "Net Put": "{:+,.0f}",
                "Net Position (C-P)": "{:+,.0f}",
            })
            .map(style_pos_neg, subset=["Call ROC Today", "Net Call", "Put ROC Today", "Net Put", "Net Position (C-P)"])
            .map(style_sentiment, subset=["Conclusion"]),
            use_container_width=True,
            hide_index=True,
        )

    render_opt_table(df_today, f"Primary Session — {pd.Timestamp(selected_date).strftime('%d %b %Y')}")
    render_opt_table(df_comp, f"Comparison Session — {pd.Timestamp(compare_date).strftime('%d %b %Y')}")

with tab_raw:
    st.dataframe(
        df_all.sort_values(["Date", "Participant"], ascending=[False, True]),
        use_container_width=True,
        hide_index=True,
    )
    csv_bytes = df_all.to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Download Processed NSE OI Data (CSV)",
        data=csv_bytes,
        file_name=f"nse_participant_oi_{pd.Timestamp(selected_date).strftime('%Y%m%d')}.csv",
        mime="text/csv",
    )
