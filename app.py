import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import time

# Page config
st.set_page_config(
    page_title="InsiderPulse – Live Insider Trading",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for cleaner look
st.markdown("""
<style>
    .main-header { font-size: 2rem; font-weight: 700; margin-bottom: 0.2rem; }
    .sub-header { color: #64748b; font-size: 0.95rem; margin-bottom: 1.5rem; }
    .metric-card { background: #f8fafc; border-radius: 12px; padding: 1rem; border: 1px solid #e2e8f0; }
    .positive { color: #16a34a; font-weight: 600; }
    .negative { color: #dc2626; font-weight: 600; }
    div[data-testid="stMetricValue"] { font-size: 1.4rem; }
</style>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.title("InsiderPulse")
    st.caption("Live SEC Form 4 data • Free")
    
    st.markdown("---")
    st.subheader("Your Identity (required by SEC)")
    user_email = st.text_input(
        "Email address",
        value="your.name@example.com",
        help="The SEC requires every request to identify who is accessing the data. Use any real email you own."
    )
    
    st.markdown("---")
    st.subheader("Quick Search")
    ticker = st.text_input("Ticker symbol", value="AAPL", placeholder="e.g. NVDA, TSLA, MSFT").upper().strip()
    
    days_back = st.slider("Look back (days)", 7, 90, 30)
    
    st.markdown("---")
    st.info("Data comes directly from the official SEC EDGAR system (same source OpenInsider uses). Completely free.")

# Header
st.markdown('<div class="main-header">InsiderPulse</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Clean live view of corporate insider buying & selling (SEC Form 4)</div>', unsafe_allow_html=True)

# Initialize session state for caching
if "last_ticker" not in st.session_state:
    st.session_state.last_ticker = None
if "trades_df" not in st.session_state:
    st.session_state.trades_df = None

def load_edgartools():
    try:
        from edgar import set_identity, Company, get_current_filings
        return set_identity, Company, get_current_filings
    except ImportError:
        st.error("edgartools is not installed. Please add it to requirements.txt and redeploy.")
        st.stop()

def fetch_company_trades(ticker: str, days: int, email: str):
    set_identity, Company, _ = load_edgartools()
    
    if not email or email == "your.name@example.com":
        st.warning("Please enter your real email in the sidebar (SEC requirement).")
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
        # Limit to avoid long load times on free tier
        for filing in filings.head(40):
            try:
                form4 = filing.obj()
                summary = form4.get_ownership_summary()
                
                # Basic info
                activity = summary.primary_activity or "Other"
                net_change = summary.net_change or 0
                net_value = summary.net_value
                
                rows.append({
                    "Filing Date": str(filing.filing_date),
                    "Insider": summary.insider_name or "Unknown",
                    "Title / Position": summary.position or "",
                    "Activity": activity,
                    "Net Shares": net_change,
                    "Net Value ($)": net_value if net_value is not None else None,
                    "Company": summary.issuer or company.name,
                    "Ticker": ticker
                })
            except Exception:
                # Skip individual filing parse errors
                continue
        
        if not rows:
            st.info("Could not parse transaction details for this ticker.")
            return None
            
        df = pd.DataFrame(rows)
        return df, company.name
        
    except Exception as e:
        st.error(f"Error fetching data: {str(e)}")
        st.caption("This can happen if the SEC is temporarily slow or the ticker has unusual filings. Try again in a minute.")
        return None

# Main content
col1, col2 = st.columns([3, 1])

with col1:
    if st.button("Load Insider Trades", type="primary", use_container_width=True):
        with st.spinner(f"Fetching latest Form 4 filings for {ticker}..."):
            result = fetch_company_trades(ticker, days_back, user_email)
            if result:
                df, company_name = result
                st.session_state.trades_df = df
                st.session_state.last_ticker = ticker
                st.session_state.company_name = company_name
                st.success(f"Loaded {len(df)} recent Form 4 filings for {company_name}")

with col2:
    st.metric("Selected Ticker", ticker)

# Display results
if st.session_state.trades_df is not None and st.session_state.last_ticker == ticker:
    df = st.session_state.trades_df
    company_name = st.session_state.get("company_name", ticker)
    
    st.subheader(f"Recent Insider Activity – {company_name} ({ticker})")
    
    # Summary metrics
    buys = df[df["Net Shares"] > 0]
    sells = df[df["Net Shares"] < 0]
    
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Filings", len(df))
    m2.metric("Buy Transactions", len(buys))
    m3.metric("Sell Transactions", len(sells))
    
    total_buy_value = buys["Net Value ($)"].sum() if not buys.empty else 0
    m4.metric("Est. Buy Value", f"${total_buy_value:,.0f}" if total_buy_value else "—")
    
    st.markdown("---")
    
    # Filters
    f1, f2 = st.columns(2)
    with f1:
        activity_filter = st.multiselect(
            "Filter by activity type",
            options=sorted(df["Activity"].dropna().unique()),
            default=list(df["Activity"].dropna().unique())
        )
    with f2:
        show_only_buys = st.checkbox("Show only purchases (positive net shares)", value=False)
    
    filtered = df.copy()
    if activity_filter:
        filtered = filtered[filtered["Activity"].isin(activity_filter)]
    if show_only_buys:
        filtered = filtered[filtered["Net Shares"] > 0]
    
    # Format for display
    display_df = filtered.copy()
    display_df["Net Shares"] = display_df["Net Shares"].apply(
        lambda x: f"+{x:,.0f}" if x > 0 else f"{x:,.0f}"
    )
    display_df["Net Value ($)"] = display_df["Net Value ($)"].apply(
        lambda x: f"${x:,.0f}" if pd.notnull(x) else "—"
    )
    
    st.dataframe(
        display_df[["Filing Date", "Insider", "Title / Position", "Activity", "Net Shares", "Net Value ($)"]],
        use_container_width=True,
        hide_index=True,
        height=420
    )
    
    # Download
    csv = filtered.to_csv(index=False)
    st.download_button(
        label="Download as CSV",
        data=csv,
        file_name=f"insider_trades_{ticker}_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv"
    )
    
else:
    st.info("Enter a ticker on the left and click **Load Insider Trades** to see live SEC Form 4 data.")

# Footer
st.markdown("---")
st.caption("""
**Notes**  
• Data is pulled live from the official U.S. Securities and Exchange Commission (EDGAR).  
• Form 4 must be filed within 2 business days of the trade.  
• “Net Shares” and “Net Value” are calculated from the filing (purchases positive, sales negative).  
• This tool is for informational purposes only and is not investment advice.  
• Built to stay free forever using public SEC data + Streamlit Community Cloud.
""")
