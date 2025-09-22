
import json, os, math
from datetime import datetime, timedelta, timezone
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_PATH = BASE_DIR / "data" / "sample_data.json"
ASSETS_CSS = BASE_DIR / "assets" / "styles.css"
LOGO_PATH = BASE_DIR / "assets" / "moshano-logo.svg"

st.set_page_config(page_title="Moshano Client Dashboard", page_icon="!", layout="wide")

@st.cache_data(ttl=60)
def load_data():
    with open(DATA_PATH, "r") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_PATH, "w") as f:
        json.dump(data, f, indent=2)

def inject_css():
    with open(ASSETS_CSS) as f:
        st.markdown(f"""<style>{f.read()}</style><div class="aurora"></div>""", unsafe_allow_html=True)

def get_merchant_by_username(data, username):
    for m in data["merchants"]:
        if m["login"]["username"] == username:
            return m
    return None

def fmt_currency(x):
    try:
        return f"₹{x:,.2f}"
    except:
        return "₹0.00"

def login_screen(data):
    inject_css()

    # full-screen centering
    c1, c2, c3 = st.columns([1,1.2,1])
    with c2:
        # Glass card
        #st.markdown("<div class='glass' style='padding:22px; margin-top:8vh;'>", unsafe_allow_html=True)
        col_logo, col_title = st.columns([0.18, 0.82])
        with col_logo:
            st.image(str(LOGO_PATH), width=42)
        with col_title:
            st.markdown("<div class='nav-brand'>Moshano Dashboard</div>", unsafe_allow_html=True)
            st.markdown("<div class='login-sub'>Secure client access</div>", unsafe_allow_html=True)

        # Form: pressing Enter submits
        with st.form("login_form", clear_on_submit=False, border=False):
            u = st.text_input("Username", key="u", placeholder="your-username")
            p = st.text_input("Password", type="password", key="p", placeholder="••••••••")
            submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)
            if submitted:
                m = get_merchant_by_username(data, (u or "").strip())
                if m and p == m["login"]["password"]:
                    st.session_state.auth = True
                    st.session_state.merchant_id = m["id"]
                    st.session_state.merchant_name = m["name"]
                    st.session_state.commission_percent = m["commission_percent"]
                    st.session_state.page = "Home"
                    # show transition overlay on next render
                    st.session_state.show_transition = True
                    st.rerun()
                else:
                    st.error("Invalid credentials.")



def header_bar(merchant_name, notifications):
    inject_css()

    # Keep the hook INSIDE the same container as the columns
    with st.container():
        st.markdown("<span id='header-glass-hook'></span>", unsafe_allow_html=True)

        left, center, right = st.columns([0.33, 0.34, 0.33], vertical_alignment="center")

        # Brand (left)
        with left:
            l1, l2 = st.columns([0.18, 0.82], vertical_alignment="center")
            with l1:
                st.image(str(LOGO_PATH), width=26)
            with l2:
                st.markdown("<div class='nav-brand'>Moshano Dashboard</div>", unsafe_allow_html=True)

        with center:
            st.empty()

        # Right cluster: Notifications | Welcome <name> | Logout
        with right:
            r1, r2, r3 = st.columns([0.44, 0.36, 0.20], vertical_alignment="center")

            with r1:
                label = f"Notifications ({len(notifications)})" if notifications else "Notifications"
                with st.popover(label, use_container_width=True):
                    for n in notifications:
                        color = {"success":"#22c55e","info":"#60a5fa","update":"#f59e0b"}.get(n.get("type","info"), "#60a5fa")
                        st.markdown(
                            f"""
                            <div style='padding:8px 10px; margin:6px 0; border:1px solid rgba(148,163,184,0.15);
                                        border-radius:10px; background:rgba(148,163,184,0.06);'>
                                <div style='color:{color}; font-weight:600;'>{n['title']}</div>
                                <div style='font-size:0.85rem; color:#94a3b8'>{n['text']}</div>
                                <div style='font-size:0.75rem; color:#64748b'>{n['time']}</div>
                            </div>
                            """,
                            unsafe_allow_html=True
                        )

            with r2:
                st.markdown(f"<div class='welcome-chip'>Welcome {merchant_name}</div>", unsafe_allow_html=True)

            with r3:
                if st.button("Logout", key="logout_btn", use_container_width=False):
                    for k in list(st.session_state.keys()):
                        del st.session_state[k]
                    st.rerun()




def sidebar_nav(active="Home"):
    pages = ["Home", "Transactions", "Payin Wallet", "Payout Wallet", "Settlement History", "Profile"]
    st.sidebar.caption("Navigation")
    choice = st.sidebar.radio(  # <-- give a real label
        "Navigation",
        pages,
        index=pages.index(active),
        label_visibility="collapsed",  # stays hidden, but no warning
    )
    if choice != active:
        st.session_state.page = choice
        st.rerun()



def page_home(data, merchant):
    mid = merchant["id"]
    commission_pct = merchant["commission_percent"]
    s_all = data["stats"][mid]["all_time"]
    s_today = data["stats"][mid]["today"]
    commission_today = round((s_today["amount_processed"] or 0) * commission_pct / 100.0, 2)
    st.markdown(f"""
    <div class='cards'>
      <div class='card'>
        <div class='title'>Total Requests Today</div>
        <div class='value'>{s_today['requests_total']:,}</div>
        <div class='sub'>All received for today</div>
      </div>
      <div class='card'>
        <div class='title'>Processed Today</div>
        <div class='value'>{s_today['requests_processed']:,}</div>
        <div class='sub'>Approved / processed</div>
      </div>
      <div class='card'>
        <div class='title'>Amount Processed (All Time)</div>
        <div class='value'>₹{s_all['amount_processed']:,.2f}</div>
        <div class='sub'>{s_all['requests_processed']:,} approved requests</div>
      </div>
      <div class='card'>
        <div class='title'>Amount Processed Today</div>
        <div class='value'>₹{s_today['amount_processed']:,.2f}</div>
        <div class='sub'>Commission Today: <b>₹{commission_today:,.2f}</b> ({commission_pct:.2f}%)</div>
      </div>
    </div>
    """, unsafe_allow_html=True)
    dfh = pd.DataFrame([h for h in data["per_hour"] if h["merchant_id"] == mid])
    if dfh.empty:
        st.info("No hourly data found.")
        return
    dfh["hour"] = pd.to_datetime(dfh["hour"])
    dfh = dfh.sort_values("hour")
    dfh["success_rate"] = np.where(dfh["received"] > 0, (dfh["approved"] / dfh["received"]) * 100.0, 0)
    col1, col2 = st.columns(2)
    with col1:
        fig = px.line(dfh, x="hour", y="success_rate", markers=True, title="Success Rate (%) vs Time", template="plotly_dark")
        fig.update_layout(height=360, margin=dict(l=10, r=10, t=40, b=10))
        fig.update_yaxes(title="Success Rate (%)", rangemode="tozero")
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        fig2 = px.bar(dfh, x="hour", y="received", title="Requests Received per Hour", template="plotly_dark")
        fig2.update_layout(height=360, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig2, use_container_width=True)
    col3, col4 = st.columns(2)
    with col3:
        fig3 = px.bar(dfh, x="hour", y="processed", title="Requests Processed per Hour", template="plotly_dark")
        fig3.update_layout(height=360, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig3, use_container_width=True)
    with col4:
        today_amt = s_today["amount_processed"] or 0
        target = max(100000, ((int(today_amt) // 100000) + 1) * 100000)
        donut = pd.DataFrame({"label": ["Processed Today", "To Next Target"],
                              "value": [today_amt, max(0, target - today_amt)]})
        fig4 = px.pie(donut, values="value", names="label", hole=0.6, title=f"Today's Progress towards ₹{target:,}", template="plotly_dark")
        fig4.update_layout(height=360, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig4, use_container_width=True)

def page_transactions(data, merchant):
    mid = merchant["id"]
    df = pd.DataFrame([t for t in data["transactions"] if t["merchant_id"] == mid])
    if df.empty:
        st.info("No transactions found for this merchant.")
        return
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    st.subheader("Transactions")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        status = st.selectbox("Status", ["All", "approved", "pending", "declined"], index=0)
    with c2:
        ttype = st.selectbox("Type", ["All", "payin", "payout"], index=0)
    with c3:
        date_from = st.date_input("From", value=df["timestamp"].min().date())
    with c4:
        date_to = st.date_input("To", value=df["timestamp"].max().date())
    mask = (df["timestamp"].dt.date >= date_from) & (df["timestamp"].dt.date <= date_to)
    if status != "All":
        mask &= (df["status"] == status)
    if ttype != "All":
        mask &= (df["type"] == ttype)
    fdf = df.loc[mask].sort_values("timestamp", ascending=False)
    st.dataframe(fdf[["id","timestamp","type","method","status","amount","customer_ref"]], use_container_width=True, height=480)

def page_wallet(data, merchant, kind="payin"):
    mid = merchant["id"]
    bal = 0.0
    hist = [h for h in data["wallet_history"][kind] if h["merchant_id"] == mid]
    if len(hist):
        bal = hist[-1]["balance_after"]
    st.subheader(("Pay-in" if kind=="payin" else "Payout") + " Wallet")
    st.markdown(f"""
    <div class='cards'>
      <div class='card'>
        <div class='title'>Current Balance</div>
        <div class='value'>₹{bal:,.2f}</div>
        <div class='sub'>Auto-updated with approved transactions</div>
      </div>
    </div>
    """, unsafe_allow_html=True)
    if hist:
        import pandas as pd
        df = pd.DataFrame(hist)
        df["date"] = pd.to_datetime(df["date"])
        st.markdown("#### History")
        st.dataframe(df.sort_values("date", ascending=False), use_container_width=True, height=420)
    else:
        st.info("No wallet history yet.")

def page_settlements(data, merchant):
    mid = merchant["id"]
    s = [x for x in data["settlements"] if x["merchant_id"] == mid]
    st.subheader("Settlement History")
    if not s:
        st.info("No settlements yet.")
        return
    df = pd.DataFrame(s)
    df["date"] = pd.to_datetime(df["date"])
    st.dataframe(df.sort_values("date", ascending=False), use_container_width=True, height=500)

def page_profile(data, merchant):
    st.subheader("Profile")
    st.caption("Update your password (demo-only; stored in local JSON for this prototype).")
    with st.form("pwd_form", border=True):
        old = st.text_input("Current Password", type="password")
        new1 = st.text_input("New Password", type="password")
        new2 = st.text_input("Confirm New Password", type="password")
        submitted = st.form_submit_button("Update Password", type="primary")
        if submitted:
            if old != merchant["login"]["password"]:
                st.error("Current password is incorrect.")
            elif len(new1) < 6:
                st.error("Choose a stronger password (min 6 chars).")
            elif new1 != new2:
                st.error("New passwords do not match.")
            else:
                for m in data["merchants"]:
                    if m["id"] == merchant["id"]:
                        m["login"]["password"] = new1
                        break
                save_data(data)
                st.success("Password updated! (demo)")
                st.balloons()

def main():
    data = load_data()

    # Auth
    if not st.session_state.get("auth"):
        login_screen(data)
        return

    # Merchant context
    m = next(x for x in data["merchants"] if x["id"] == st.session_state["merchant_id"])

    # Top nav
    header_bar(m["name"], data.get("notifications", []))

    # One-time post-login overlay (prevents the jarring flash)
    if st.session_state.get("show_transition"):
        st.markdown("<div class='moshano-overlay'></div>", unsafe_allow_html=True)
        st.session_state.show_transition = False

    # Sidebar nav
    st.session_state.setdefault("page", "Home")
    sidebar_nav(active=st.session_state["page"])

    # Router
    page = st.session_state["page"]
    if page == "Home":
        page_home(data, m)
    elif page == "Transactions":
        page_transactions(data, m)
    elif page == "Payin Wallet":
        page_wallet(data, m, kind="payin")
    elif page == "Payout Wallet":
        page_wallet(data, m, kind="payout")
    elif page == "Settlement History":
        page_settlements(data, m)
    elif page == "Profile":
        page_profile(data, m)


if __name__ == "__main__":
    main()
