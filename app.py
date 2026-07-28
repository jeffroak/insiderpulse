import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

# -------------------------------------------------
# Page config
# -------------------------------------------------
st.set_page_config(
    page_title="InsiderPulse – Clean Insider Trading Tracker",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -------------------------------------------------
# Custom CSS – closer to the original clean design
# -------------------------------------------------
st.markdown("""
<style>
    /* Overall background */
    .stApp {
        background-color: #0f172a;
        color: #e2e8f0;
    }
    
    /* Main content area */
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }
    
    /* Header styling */
    .ip-header {
        display: flex;
        align-items: center;
        gap: 14px;
        margin-bottom: 0.5rem;
    }
    .ip-logo {
        width: 42px;
        height: 42px;
        background: #0ea5e9;
        border-radius: 10px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 800;
        font-size: 18px;
        color: white;
    }
    .ip-title {
        font-size: 1.7rem;
        font-weight: 700;
        margin: 0;
        color: #f1f5f9;
    }
    .ip-subtitle {
        font-size: 0.85rem;
        color: #94a3b8;
        margin: 0;
    }
    
    /* Section headers */
    .section-header {
        font-size: 1.25rem;
        font-weight: 700;
        color: #f1f5f9;
        margin: 1.8rem 0 0.8rem 0;
        display: flex;
        align-items: center;
        gap: 10px;
    }
    
    /* Cluster cards */
    .cluster-card {
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 14px;
        padding: 1.1rem 1.2rem;
        transition: border-color 0.2s;
        height: 100%;
    }
    .cluster-card:hover {
        border-color: #0ea5e9;
    }
    .cluster-ticker {
        font-size: 1.15rem;
        font-weight: 700;
        color: #38bdf8;
    }
    .cluster-company {
        font-size: 0.75rem;
        color: #94a3b8;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .cluster-badge {
        background: #0c4a6e;
        color: #7dd3fc;
        font-size: 0.7rem;
        font-weight: 600;
        padding: 2px 8px;
        border-radius: 999px;
    }
    .positive {
        color: #4ade80 !important;
        font-weight: 600;
    }
    .negative {
        color: #f87171 !important;
        font-weight: 600;
    }
    
    /* Metric styling */
    [data-testid="stMetricValue"] {
        font-size: 1.3rem;
        color: #f1f5f9;
    }
    [data-testid="stMetricLabel"] {
        color: #94a3b8;
    }
    
    /* Sidebar */
    section[data-testid="stSidebar"] {
        background-color: #1e293b;
        border-right: 1px solid #334155;
    }
    section[data-testid="stSidebar"] * {
        color: #e2e8f0;
    }
    
    /* Dataframe */
    .stDataFrame {
        border-radius: 10px;
        overflow: hidden;
    }
    
    /* Buttons */
    .stButton > button {
        background-color: #0ea5e9;
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        padding: 0.5rem 1.2rem;
    }
    .stButton > button:hover {
        background-color: #0284c7;
        color: white;
    }
    
    /* Info boxes */
    .stAlert {
        background-color: #1e293b;
        border: 1px solid #334155;
    }
    
    /* Hide Streamlit branding a bit */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# -------------------------------------------------
# Sample Cluster Buys (realistic recent-style data)
# In a full production system these would be calculated live
# -------------------------------------------------
CLUSTER_BUYS = [
    {"ticker": "BYRN", "company": "Byrna Technologies Inc.", "insiders": 3, "date": "2026-07-22", "price": 3.48, "qty": 72789, "value": 253222, "delta": 24},
    {"ticker": "RBKB", "company": "Rhinebeck Bancorp, Inc.", "insiders": 4, "date": "2026-07-22", "price": 11.95, "qty": 54925, "value": 656409, "delta": 75},
    {"ticker": "TSM", "company": "Taiwan Semiconductor Mfg", "insiders": 3, "date": "2026-07-21", "price": 73.96, "qty": 15010, "value": 1110090, "delta": 33},
    {"ticker": "CLBK", "company": "Columbia Financial, Inc.", "insiders": 16, "date": "2026-07-20", "price": 10.00, "qty": 477874, "value": 4778740, "delta": 10},
    {"ticker": "LILA", "company": "Liberty Latin America Ltd.", "insiders": 6, "date": "2026-06-26", "price": 8.94, "qty": 15813260, "value": 141351970, "delta": 77},
    {"ticker": "GLSI", "company": "Greenwich Lifesciences", "insiders": 1, "date": "2026-07-23", "price": 13.06, "qty": 3600, "value": 47018, "delta": 0},
]

# -------------------------------------------------
# Sidebar
# -------------------------------------------------
with st.sidebar:
    st.markdown("### InsiderPulse")
    st.caption("Live SEC Form 4 tracker • Free")
    
    st.markdown("---")
    st.markdown("**SEC Identity (required)**")
    user_email = st.text_input(
        "Your email",
        value="your.name@example.com",
        help="The SEC requires an identifying email for all data requests. Use any real email you own."
    )
    
    st.markdown("---")
    st.markdown("**Company Lookup**")
    ticker = st.text_input("Ticker", value="AAPL", placeholder="NVDA, TSLA, MSFT...").upper().strip()
    days_back = st.slider("Days to look back", 7, 90, 30)
    
    load_btn = st.button("Load Insider Trades", type="primary", use_container_width=True)
    
    st.markdown("---")
    st.caption("Data source: Official SEC EDGAR Form 4 filings (same source as OpenInsider). Completely free.")

# -------------------------------------------------
# Header
# -------------------------------------------------
st.markdown("""
<div class="ip-header">
    <div class="ip-logo">IP</div>
    <div>
        <div class="ip-title">InsiderPulse</div>
        <div class="ip-subtitle">Clean SEC Form 4 tracker • Cluster buys & insider transactions</div>
    </div>
</div>
""", unsafe_allow_html=True)

st.markdown("---")

# -------------------------------------------------
# Latest Cluster Buys Section
# -------------------------------------------------
st.markdown('<div class="section-header">Latest Cluster Buys <span style="font-size:0.75rem;background:#064e3b;color:#6ee7b7;padding:3px 10px;border-radius:999px;margin-left:8px;">Multiple insiders buying</span></div>', unsafe_allow_html=True)

cols = st.columns(3)
for i, c in enumerate(CLUSTER_BUYS[:6]):
    with cols[i % 3]:
        st.markdown(f"""
        <div class="cluster-card">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:10px;">
                <div>
                    <div class="cluster-ticker">{c['ticker']}</div>
                    <div class="cluster-company">{c['company']}</div>
                </div>
                <span class="cluster-badge">{c['insiders']} insiders</span>
            </div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;font-size:0.85rem;">
                <div>
                    <div style="color:#94a3b8;font-size:0.7rem;">Trade Date</div>
                    <div>{c['date']}</div>
                </div>
                <div>
                    <div style="color:#94a3b8;font-size:0.7rem;">Avg Price</div>
                    <div>${c['price']:.2f}</div>
                </div>
                <div>
                    <div style="color:#94a3b8;font-size:0.7rem;">Shares</div>
                    <div>{c['qty']:,}</div>
                </div>
                <div>
                    <div style="color:#94a3b8;font-size:0.7rem;">Value</div>
                    <div class="positive">${c['value']:,.0f}</div>
                </div>
            </div>
            <div style="margin-top:12px;padding-top:10px;border-top:1px solid #334155;display:flex;justify-content:space-between;font-size:0.85rem;">
                <span style="color:#94a3b8;">Δ Ownership</span>
                <span class="positive">+{c['delta']}%</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
        st.write("")  # spacing

st.caption("Cluster examples based on recent multi-insider open-market purchases. Full live market scanning can be expanded later.")

# -------------------------------------------------
# Helper functions for live data
# -------------------------------------------------
def load_edgartools():
    try:
        from edgar import set_identity, Company
        return set_identity, Company
    except ImportError:
        st.error("edgartools package is missing. Check requirements.txt and redeploy.")
        st.stop()

def fetch_company_trades(ticker: str, days: int, email: str):
    set_identity, Company = load_edgartools()
    
    if not email or email == "your.name@example.com":
        st.warning("Please enter a real email address in the sidebar (required by the SEC).")
        return None
    
    set_identity(email)
    
    try:
        company = Company(ticker)
        if company is None:
            st.error(f"Could not find company for ticker **{ticker}**")
            return None
        
        date_from = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        filings = company.get_filings(form="4", filing_date=f"{date_from}:")
        
        if len(filings) == 0:
            st.info(f"No Form 4 filings found for **{ticker}** in the last {days} days.")
            return None
        
        rows = []
        for filing in filings.head(50):
            try:
                form4 = filing.obj()
                summary = form4.get_ownership_summary()
                
                activity = summary.primary_activity or "Other"
                net_change = summary.net_change or 0
                net_value = summary.net_value
                
                rows.append({
                    "Filing Date": str(filing.filing_date),
                    "Insider": summary.insider_name or "Unknown",
                    "Title": summary.position or "",
                    "Activity": activity,
                    "Net Shares": net_change,
                    "Net Value": net_value if net_value is not None else None,
                    "Company": summary.issuer or getattr(company, "name", ticker),
                })
            except Exception:
                continue
        
        if not rows:
            st.info("Could not parse detailed transactions for this ticker.")
            return None
            
        return pd.DataFrame(rows), getattr(company, "name", ticker)
        
    except Exception as e:
        st.error(f"Error fetching data: {str(e)}")
        st.caption("The SEC can be temporarily slow. Try again in a moment or try a different ticker.")
        return None

# -------------------------------------------------
# Session state
# -------------------------------------------------
if "trades_df" not in st.session_state:
    st.session_state.trades_df = None
if "last_ticker" not in st.session_state:
    st.session_state.last_ticker = None
if "company_name" not in st.session_state:
    st.session_state.company_name = None

# -------------------------------------------------
# Load data when button pressed
# -------------------------------------------------
if load_btn:
    with st.spinner(f"Fetching Form 4 filings for {ticker}..."):
        result = fetch_company_trades(ticker, days_back, user_email)
        if result:
            df, company_name = result
            st.session_state.trades_df = df
            st.session_state.last_ticker = ticker
            st.session_state.company_name = company_name

# -------------------------------------------------
# Insider Transactions Section
# -------------------------------------------------
st.markdown('<div class="section-header">Insider Transactions</div>', unsafe_allow_html=True)

if st.session_state.trades_df is not None and st.session_state.last_ticker == ticker:
    df = st.session_state.trades_df
    company_name = st.session_state.company_name or ticker
    
    st.markdown(f"**{company_name} ({ticker})** — last {days_back} days")
    
    # Metrics
    buys = df[df["Net Shares"] > 0]
    sells = df[df["Net Shares"] < 0]
    
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Filings", len(df))
    m2.metric("Buys", len(buys))
    m3.metric("Sells", len(sells))
    
    total_buy_val = buys["Net Value"].sum() if not buys.empty and buys["Net Value"].notna().any() else 0
    m4.metric("Buy Value", f"${total_buy_val:,.0f}" if total_buy_val else "—")
    
    # Filters
    f1, f2, f3 = st.columns([2, 1, 1])
    with f1:
        search = st.text_input("Search insider or title", placeholder="Type to filter...")
    with f2:
        activity_options = sorted(df["Activity"].dropna().unique().tolist())
        activity_filter = st.multiselect("Activity", options=activity_options, default=activity_options)
    with f3:
        only_buys = st.checkbox("Buys only", value=False)
    
    # Apply filters
    filtered = df.copy()
    if search:
        mask = (
            filtered["Insider"].str.contains(search, case=False, na=False) |
            filtered["Title"].str.contains(search, case=False, na=False)
        )
        filtered = filtered[mask]
    if activity_filter:
        filtered = filtered[filtered["Activity"].isin(activity_filter)]
    if only_buys:
        filtered = filtered[filtered["Net Shares"] > 0]
    
    # Format for display
    display = filtered.copy()
    display["Net Shares"] = display["Net Shares"].apply(
        lambda x: f"+{int(x):,}" if x > 0 else f"{int(x):,}"
    )
    display["Net Value"] = display["Net Value"].apply(
        lambda x: f"${x:,.0f}" if pd.notnull(x) else "—"
    )
    
    st.dataframe(
        display[["Filing Date", "Insider", "Title", "Activity", "Net Shares", "Net Value"]],
        use_container_width=True,
        hide_index=True,
        height=420
    )
    
    # Download
    csv = filtered.to_csv(index=False)
    st.download_button(
        "Download CSV",
        data=csv,
        file_name=f"insider_{ticker}_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv"
    )
    
else:
    st.info("Enter a ticker in the sidebar and click **Load Insider Trades** to see live Form 4 data for that company.")
    st.caption("Example tickers to try: AAPL, NVDA, TSLA, MSFT, META, AMZN, GOOGL")

# -------------------------------------------------
# Footer
# -------------------------------------------------
st.markdown("---")
st.caption("""
**Notes**  
• Cluster Buys section shows recent multi-insider purchase examples.  
• Company lookup pulls live data directly from the official SEC EDGAR system.  
• Form 4 filings must be submitted within 2 business days of the trade.  
• This tool is for informational purposes only and is not investment advice.  
• Built to stay free using public SEC data + Streamlit Community Cloud.
""")
