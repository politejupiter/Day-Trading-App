"""Day-Trading Desk: a local market dashboard and learning app.

Run with:  bash start.command   (or: streamlit run app.py)
Educational tool only, not financial advice. Data is free Yahoo Finance data and may be delayed.
"""
from __future__ import annotations

import datetime as dt
import os
import random
import signal
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import data
import learn

st.set_page_config(page_title="Day-Trading Desk", page_icon="📈", layout="wide")

APP_DIR = Path(__file__).parent
DATA_DIR = Path(os.environ.get("DTD_DATA", APP_DIR))
DATA_DIR.mkdir(parents=True, exist_ok=True)
JOURNAL = DATA_DIR / "journal.csv"
VERSION = (APP_DIR / "VERSION").read_text().strip() if (APP_DIR / "VERSION").exists() else "dev"
UP, DOWN = "#26a69a", "#ef5350"


# ---------------------------------------------------------------- cached loaders

@st.cache_data(ttl=300, show_spinner=False)
def load_daily(tickers: tuple[str, ...]):
    return data.fetch_daily(list(tickers))


@st.cache_data(ttl=120, show_spinner=False)
def load_intraday(ticker: str, interval: str, period: str):
    return data.fetch_intraday(ticker, interval, period)


@st.cache_data(ttl=600, show_spinner=False)
def load_news(tickers: tuple[str, ...]):
    return data.fetch_news(list(tickers))


def ago(t: dt.datetime | None) -> str:
    if not t:
        return ""
    mins = int((dt.datetime.now(dt.timezone.utc) - t).total_seconds() / 60)
    if mins < 60:
        return f"{mins} min ago"
    if mins < 1440:
        return f"{mins // 60} h ago"
    return f"{mins // 1440} d ago"


# ---------------------------------------------------------------- sidebar

with st.sidebar:
    st.title("📈 Day-Trading Desk")
    st.caption(f"Market: **{data.market_status()}**")
    wl_text = st.text_area("Watchlist (comma-separated)", ", ".join(data.DEFAULT_WATCHLIST), height=90, key="watchlist")
    WATCH = [t.strip().upper() for t in wl_text.split(",") if t.strip()][:20]
    if st.button("🔄 Refresh data now", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    st.caption(f"Last loaded: {dt.datetime.now(data.NY):%a %b %d, %I:%M %p} ET. Prices refresh every 5 min, news every 10.")
    st.divider()
    if st.button("⏻ Quit Day-Trading Desk", use_container_width=True, key="quit"):
        st.success("Stopped. You can close this window.")
        os.kill(os.getpid(), signal.SIGTERM)
    st.caption(f"Version {VERSION} · updates install automatically when you reopen the app.")
    st.caption("⚠️ Educational tool, not financial advice. Free Yahoo Finance data can be delayed up to 15 minutes. "
               "Always check prices in your broker before placing an order.")

with st.spinner("Loading market data…"):
    daily = load_daily(tuple(WATCH + list(data.MACRO) + (["SPY"] if "SPY" not in WATCH else [])))

snaps = {t: data.snapshot(t, daily[t]) for t in WATCH if t in daily and len(daily[t]) > 30}
missing = [t for t in WATCH if t not in snaps]

tab_brief, tab_dive, tab_news, tab_learn, tab_risk = st.tabs(
    ["📊 Market Brief", "🔍 Ticker Deep Dive", "📰 News", "📚 Learn", "🧮 Risk & Journal"])

# ================================================================ MARKET BRIEF
with tab_brief:
    st.header(f"Market brief · {dt.datetime.now(data.NY):%A, %B %d}")
    if missing:
        st.warning(f"No data for: {', '.join(missing)}. Check the ticker symbols.")

    spy = snaps.get("SPY") or (data.snapshot("SPY", daily["SPY"]) if "SPY" in daily else None)
    if spy:
        regime, why = data.market_regime(spy)
        icon = {"Uptrend": "🟢", "Downtrend": "🔴", "Mixed": "🟡"}[regime]
        st.subheader(f"{icon} Market regime: {regime}")
        st.write(why)

    st.markdown("#### Macro gauges")
    cols = st.columns(len(data.MACRO))
    for col, (sym, (label, helptext)) in zip(cols, data.MACRO.items()):
        df = daily.get(sym)
        if df is None or len(df) < 2:
            col.metric(label, "n/a")
            continue
        last, prev = df["Close"].iloc[-1], df["Close"].iloc[-2]
        col.metric(label, f"{last:,.2f}", f"{(last / prev - 1) * 100:+.2f}%", help=helptext,
                   delta_color="inverse" if sym in ("^VIX", "^TNX") else "normal")
    if "^VIX" in daily:
        st.caption(f"**VIX read:** {data.vix_read(daily['^VIX']['Close'].iloc[-1])} "
                   "Rising yields and a rising dollar tend to pressure growth/tech stocks.")

    st.markdown("#### Watchlist")
    rows = [{k: v for k, v in s.items() if not k.startswith("_")} for s in snaps.values()]
    if rows:
        tbl = pd.DataFrame(rows).set_index("Ticker")
        tbl.insert(0, "Name", [data.DEFAULT_WATCHLIST.get(t, "") for t in tbl.index])

        def color(v):
            if isinstance(v, (int, float)) and v == v:
                return f"color: {UP}" if v > 0 else f"color: {DOWN}" if v < 0 else ""
            return ""

        st.dataframe(
            tbl.style.format({"Price": "{:,.2f}", "Change %": "{:+.2f}", "Gap %": "{:+.2f}", "Rel. volume": "{:.2f}×",
                              "RSI(14)": "{:.0f}", "ATR %": "{:.2f}", "From 52w high %": "{:+.1f}"})
            .map(color, subset=["Change %", "Gap %"]),
            use_container_width=True, height=min(40 + 35 * len(tbl), 600))
        st.caption("**Rel. volume** = today vs the 20-day average. **ATR %** = a normal day's range as % of price. "
                   "**Trend** compares price with its 50- and 200-day averages. Hover over headers for full names.")

    st.markdown("#### What to watch today")
    notes = [n for s in snaps.values() for n in data.signals(s)]
    if snaps:
        movers = sorted(snaps.values(), key=lambda s: abs(s["Change %"]), reverse=True)[:3]
        st.write("**Biggest movers:** " + ", ".join(f"{m['Ticker']} {m['Change %']:+.2f}%" for m in movers))
    if notes:
        for lvl, txt in notes:
            {"bull": st.success, "bear": st.error, "info": st.info}[lvl](txt)
    else:
        st.write("No unusual signals on your watchlist right now: a quiet tape. Quiet days are fine days to not trade.")

    with st.expander("📅 Recurring market-moving events (check an economic calendar each morning)"):
        for name, desc in learn.EVENTS:
            st.markdown(f"- **{name}**: {desc}")
        st.markdown("Free calendars: [Investing.com economic calendar](https://www.investing.com/economic-calendar/), "
                    "[Earnings Whispers](https://www.earningswhispers.com/calendar).")

# ================================================================ DEEP DIVE
with tab_dive:
    if not snaps:
        st.info("Add at least one valid ticker in the sidebar.")
    else:
        c1, c2, c3 = st.columns([2, 1, 1])
        tk = c1.selectbox("Ticker", list(snaps), key="dive_ticker")
        interval = c2.selectbox("Intraday candles", ["1m", "5m", "15m", "30m"], index=1, key="dive_interval")
        days = c3.selectbox("Days shown", [1, 2, 5], index=0, key="dive_days")
        s = snaps[tk]
        d = s["_d"]
        prev = d.iloc[-2]

        m = st.columns(5)
        m[0].metric("Price", f"{s['Price']:,.2f}", f"{s['Change %']:+.2f}%")
        m[1].metric("RSI (14, daily)", f"{s['RSI(14)']:.0f}")
        m[2].metric("ATR (normal daily range)", f"${d['ATR'].iloc[-1]:.2f}")
        m[3].metric("Rel. volume", f"{s['Rel. volume']:.2f}×")
        m[4].metric("Trend", s["Trend"])

        st.markdown(f"**Key levels:** previous close **{prev['Close']:.2f}** · previous high **{prev['High']:.2f}** · "
                    f"previous low **{prev['Low']:.2f}** · 52-week high **{s['_hi52']:.2f}** · 52-week low **{s['_lo52']:.2f}**")

        period = "7d" if interval == "1m" else "5d" if days <= 5 else "1mo"
        intra = load_intraday(tk, interval, period)
        if intra.empty:
            st.warning("No intraday data right now (market closed for a long weekend, or the data source is down).")
        else:
            intra = data.add_vwap(intra)
            keep = sorted(set(intra.index.date))[-days:]
            iv = intra[[x in keep for x in intra.index.date]]
            fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.78, 0.22], vertical_spacing=0.03)
            fig.add_trace(go.Candlestick(x=iv.index, open=iv["Open"], high=iv["High"], low=iv["Low"], close=iv["Close"],
                                         name=tk, increasing_line_color=UP, decreasing_line_color=DOWN), 1, 1)
            fig.add_trace(go.Scatter(x=iv.index, y=iv["VWAP"], name="VWAP", line=dict(color="#f2c14e", width=2)), 1, 1)
            fig.add_trace(go.Scatter(x=iv.index, y=iv["EMA9"], name="EMA 9", line=dict(color="#7cb5ec", width=1)), 1, 1)
            fig.add_trace(go.Scatter(x=iv.index, y=iv["EMA21"], name="EMA 21", line=dict(color="#c792ea", width=1)), 1, 1)
            fig.add_hline(y=prev["High"], line_dash="dot", line_color="#888", annotation_text="prev high", row=1, col=1)
            fig.add_hline(y=prev["Low"], line_dash="dot", line_color="#888", annotation_text="prev low", row=1, col=1)
            fig.add_trace(go.Bar(x=iv.index, y=iv["Volume"], name="Volume",
                                 marker_color=[UP if c >= o else DOWN for o, c in zip(iv["Open"], iv["Close"])]), 2, 1)
            fig.update_layout(title=f"{tk} · {interval} candles (intraday)", height=560, xaxis_rangeslider_visible=False,
                              margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=1.04))
            fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"]), dict(bounds=[16, 9.5], pattern="hour")])
            st.plotly_chart(fig, use_container_width=True)
            last = iv.iloc[-1]
            side = "above" if last["Close"] > last["VWAP"] else "below"
            st.caption(f"Price is **{side} VWAP** ({last['VWAP']:.2f}): "
                       f"{'buyers have had the upper hand today.' if side == 'above' else 'sellers have had the upper hand today.'}")

            pats = learn.detect(iv, lookback=12)
            if pats:
                st.markdown("**Candlestick patterns in the last 12 intraday candles** (read their meaning in the Learn tab):")
                st.write(" · ".join(f"{t:%H:%M} **{n}**" for t, n in pats[-8:]))

        dv = d.tail(120)
        fig2 = make_subplots(rows=3, cols=1, shared_xaxes=True, row_heights=[0.6, 0.2, 0.2], vertical_spacing=0.03)
        fig2.add_trace(go.Candlestick(x=dv.index, open=dv["Open"], high=dv["High"], low=dv["Low"], close=dv["Close"],
                                      name=tk, increasing_line_color=UP, decreasing_line_color=DOWN), 1, 1)
        for n, colr in ((20, "#7cb5ec"), (50, "#f2c14e"), (200, "#ef9a9a")):
            fig2.add_trace(go.Scatter(x=dv.index, y=dv[f"SMA{n}"], name=f"SMA {n}", line=dict(color=colr, width=1.4)), 1, 1)
        fig2.add_trace(go.Scatter(x=dv.index, y=dv["RSI"], name="RSI", line=dict(color="#c792ea")), 2, 1)
        fig2.add_hline(y=70, line_dash="dot", line_color=DOWN, row=2, col=1)
        fig2.add_hline(y=30, line_dash="dot", line_color=UP, row=2, col=1)
        fig2.add_trace(go.Bar(x=dv.index, y=dv["MACDhist"], name="MACD hist",
                              marker_color=[UP if v >= 0 else DOWN for v in dv["MACDhist"]]), 3, 1)
        fig2.add_trace(go.Scatter(x=dv.index, y=dv["MACD"], name="MACD", line=dict(color="#7cb5ec", width=1)), 3, 1)
        fig2.add_trace(go.Scatter(x=dv.index, y=dv["MACDsig"], name="Signal", line=dict(color="#f2c14e", width=1)), 3, 1)
        fig2.update_layout(title=f"{tk} · daily (last 6 months) with RSI and MACD", height=640,
                           xaxis_rangeslider_visible=False, margin=dict(l=10, r=10, t=40, b=10),
                           legend=dict(orientation="h", y=1.03))
        fig2.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])
        st.plotly_chart(fig2, use_container_width=True)

        dp = learn.detect(d, lookback=10)
        if dp:
            st.markdown("**Daily candlestick patterns (last 10 sessions):** " +
                        " · ".join(f"{t:%b %d} **{n}**" for t, n in dp))
        for lvl, txt in data.signals(s):
            {"bull": st.success, "bear": st.error, "info": st.info}[lvl](txt)

        st.markdown(f"#### Latest {tk} news")
        for n in [x for x in load_news((tk,))][:6]:
            st.markdown(f"**[{n['title']}]({n['url']})**  \n<small>{n['provider']} · {ago(n['time'])}</small>",
                        unsafe_allow_html=True)

# ================================================================ NEWS
with tab_news:
    st.header("Latest news for your watchlist")
    with st.spinner("Fetching headlines…"):
        news = load_news(tuple(WATCH))
    pick = st.multiselect("Filter by ticker", WATCH, key="news_filter")
    shown = [n for n in news if not pick or set(pick) & set(n["tickers"])]
    st.caption(f"{len(shown)} headlines, newest first. Source: Yahoo Finance.")
    for n in shown[:60]:
        with st.container(border=True):
            st.markdown(f"**[{n['title']}]({n['url']})**")
            st.caption(f"{' '.join('`' + t + '`' for t in n['tickers'])} · {n['provider']} · {ago(n['time'])}")
            if n["summary"]:
                st.write(n["summary"][:300] + ("…" if len(n["summary"]) > 300 else ""))

# ================================================================ LEARN
with tab_learn:
    st.header("Learn: candlesticks, indicators and market structure")
    l1, l2, l3, l4, l5 = st.tabs(["🕯️ Candlestick patterns", "📐 Indicators", "🔀 Market structure & shifts",
                                  "🛡️ Risk rules", "🎯 Pattern quiz"])
    with l1:
        st.write("Read candles from left to right: **green** = closed higher than it opened, **red** = closed lower. "
                 "The thick part is the **body** (open to close); the thin lines are **wicks** (the high and low). "
                 "Grey candles show the trend before the pattern; the dashed box is the pattern itself.")
        st.info("Patterns are probabilities, not guarantees. They work best at key levels (support/resistance, VWAP), "
                "with higher volume, and with a confirmation candle. Never trade a pattern without a stop.")
        kinds = sorted({p["kind"] for p in learn.PATTERNS})
        kf = st.multiselect("Show only", kinds, key="pattern_filter")
        pats = [p for p in learn.PATTERNS if not kf or p["kind"] in kf]
        for row in range(0, len(pats), 3):
            cols = st.columns(3)
            for col, p in zip(cols, pats[row:row + 3]):
                with col.container(border=True):
                    st.markdown(f"**{p['name']}**  \n<small>{p['kind']}</small>", unsafe_allow_html=True)
                    st.markdown(learn.candles_svg(p["candles"], p["n"]), unsafe_allow_html=True)
                    st.markdown(f"**Looks like:** {p['look']}")
                    with st.expander("What it means & how to trade it"):
                        st.markdown(f"**Meaning:** {p['means']}\n\n**How traders use it:** {p['use']}")
    with l2:
        for name, what, how in learn.INDICATORS:
            with st.expander(name):
                st.markdown(f"**What it is:** {what}\n\n**How to read it:** {how}")
        st.caption("You can see every one of these on the Ticker Deep Dive charts.")
    with l3:
        for name, body in learn.STRUCTURE:
            with st.expander(name):
                st.write(body)
    with l4:
        st.subheader("The rules that keep beginners in the game")
        for r in learn.RISK_RULES:
            st.markdown(f"- {r}")
        st.warning("Most beginner day traders lose money in their first year. Treat the first months as paid education: "
                   "paper trade, keep a journal, and only add real money once your journal shows a real edge.")
    with l5:
        ss = st.session_state
        ss.setdefault("quiz_score", 0)
        ss.setdefault("quiz_total", 0)
        if "quiz_pat" not in ss:
            ss.quiz_pat = random.choice(learn.PATTERNS)["name"]
            ss.quiz_answered = False
        p = next(x for x in learn.PATTERNS if x["name"] == ss.quiz_pat)
        st.markdown(f"**Score: {ss.quiz_score} / {ss.quiz_total}**")
        st.markdown(learn.candles_svg(p["candles"], p["n"], width=300, height=200), unsafe_allow_html=True)
        st.write("Name the highlighted pattern:")
        rnd = random.Random(ss.quiz_pat + str(ss.quiz_total))
        options = rnd.sample([x["name"] for x in learn.PATTERNS if x["name"] != p["name"]], 3) + [p["name"]]
        rnd.shuffle(options)
        choice = st.radio("Your answer", options, index=None, key=f"quiz_{ss.quiz_total}", label_visibility="collapsed")
        if choice and not ss.quiz_answered:
            ss.quiz_answered = True
            ss.quiz_total += 1
            ss.quiz_last = choice
            if choice == p["name"]:
                ss.quiz_score += 1
            st.rerun()
        if ss.quiz_answered:
            if ss.quiz_last == p["name"]:
                st.success(f"Correct: **{p['name']}** ({p['kind']}). {p['means']}")
            else:
                st.error(f"Not quite. It's a **{p['name']}** ({p['kind']}). {p['look']}")
            if st.button("Next pattern ➜", key="quiz_next"):
                ss.quiz_pat = random.choice([x["name"] for x in learn.PATTERNS if x["name"] != p["name"]])
                ss.quiz_answered = False
                st.rerun()

# ================================================================ RISK & JOURNAL
with tab_risk:
    st.header("Position size calculator")
    st.write("Work out how many shares to buy so that hitting your stop loses only the amount you chose to risk.")
    c = st.columns(4)
    acct = c[0].number_input("Account size ($)", min_value=0.0, value=2000.0, step=100.0, key="acct")
    risk_pct = c[1].number_input("Risk per trade (%)", min_value=0.1, max_value=5.0, value=1.0, step=0.25, key="riskpct")
    entry = c[2].number_input("Entry price ($)", min_value=0.0, value=100.0, step=0.01, key="entry")
    stop = c[3].number_input("Stop-loss price ($)", min_value=0.0, value=98.0, step=0.01, key="stop")
    per_share = abs(entry - stop)
    if per_share > 0 and entry > 0:
        risk_d = acct * risk_pct / 100
        shares = int(risk_d // per_share)
        cost = shares * entry
        side = "Long" if stop < entry else "Short"
        r = st.columns(4)
        r[0].metric("Shares", f"{shares:,}")
        r[1].metric("Max loss if stopped", f"${shares * per_share:,.2f}")
        r[2].metric("Position cost", f"${cost:,.2f}")
        r[3].metric("Direction", side)
        sgn = 1 if side == "Long" else -1
        st.write(f"**Targets:** 1R = ${entry + sgn * per_share:,.2f} · 2R = ${entry + sgn * 2 * per_share:,.2f} · "
                 f"3R = ${entry + sgn * 3 * per_share:,.2f}")
        if cost > acct:
            st.warning("This position costs more than your account. You'd need margin; use a wider-range stock or a smaller position.")
    else:
        st.info("Enter an entry and a stop that are different.")

    st.divider()
    st.header("Trade journal")
    st.caption(f"Saved on your laptop at {JOURNAL}. Log paper trades too: that's how you find out if you have an edge.")
    with st.form("journal_form", clear_on_submit=True):
        f = st.columns(4)
        j_date = f[0].date_input("Date", dt.date.today(), key="j_date")
        j_tk = f[1].text_input("Ticker", key="j_tk").upper()
        j_side = f[2].selectbox("Side", ["Long", "Short"], key="j_side")
        j_paper = f[3].selectbox("Account", ["Paper", "Real"], key="j_paper")
        g = st.columns(4)
        j_entry = g[0].number_input("Entry", min_value=0.0, step=0.01, key="j_entry")
        j_exit = g[1].number_input("Exit", min_value=0.0, step=0.01, key="j_exit")
        j_stop = g[2].number_input("Stop", min_value=0.0, step=0.01, key="j_stop")
        j_sh = g[3].number_input("Shares", min_value=0, step=1, key="j_sh")
        j_setup = st.text_input("Setup (e.g. VWAP bounce, bullish engulfing at support)", key="j_setup")
        j_notes = st.text_area("What went right / wrong? Did you follow your plan?", key="j_notes")
        if st.form_submit_button("Save trade"):
            if not j_tk or not j_entry or not j_exit or not j_sh:
                st.error("Fill in ticker, entry, exit and shares.")
            else:
                sgn = 1 if j_side == "Long" else -1
                pnl = sgn * (j_exit - j_entry) * j_sh
                risk = abs(j_entry - j_stop) * j_sh if j_stop else float("nan")
                row = pd.DataFrame([{"date": j_date, "ticker": j_tk, "side": j_side, "account": j_paper,
                                     "entry": j_entry, "exit": j_exit, "stop": j_stop, "shares": j_sh,
                                     "pnl": round(pnl, 2), "R": round(pnl / risk, 2) if risk else None,
                                     "setup": j_setup, "notes": j_notes}])
                row.to_csv(JOURNAL, mode="a", header=not JOURNAL.exists(), index=False)
                st.success(f"Saved. P&L ${pnl:,.2f}.")
    if JOURNAL.exists():
        j = pd.read_csv(JOURNAL)
        if len(j):
            wins = (j["pnl"] > 0).mean() * 100
            k = st.columns(4)
            k[0].metric("Trades", len(j))
            k[1].metric("Win rate", f"{wins:.0f}%")
            k[2].metric("Average R", f"{j['R'].mean():.2f}" if j["R"].notna().any() else "n/a")
            k[3].metric("Total P&L", f"${j['pnl'].sum():,.2f}")
            st.dataframe(j.iloc[::-1], use_container_width=True, hide_index=True)
            if len(j) < 30:
                st.caption(f"{30 - len(j)} more trades before these stats start to mean anything.")
