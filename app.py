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

_ICON = Path(__file__).parent / "icon.png"
st.set_page_config(page_title="Day-Trading Desk", page_icon=str(_ICON) if _ICON.exists() else "📈", layout="wide")

APP_DIR = Path(__file__).parent
DATA_DIR = Path(os.environ.get("DTD_DATA", APP_DIR))
DATA_DIR.mkdir(parents=True, exist_ok=True)
JOURNAL = DATA_DIR / "journal.csv"
VERSION = (APP_DIR / "VERSION").read_text().strip() if (APP_DIR / "VERSION").exists() else "dev"
UP, DOWN = "#26a69a", "#ef5350"
ACCENT, ACCENT2, GOLD = "#5b6cff", "#00c9a7", "#f2c14e"

# Colours are semi-transparent so the page looks right in both the light and dark macOS themes.
st.markdown("""
<style>
.block-container{padding-top:3.2rem;max-width:1500px}
[data-testid="stMetric"]{background:rgba(127,127,127,.07);border:1px solid rgba(127,127,127,.18);border-radius:14px;padding:12px 16px}
.stTabs [data-baseweb="tab-list"]{gap:6px}
.stTabs [data-baseweb="tab"]{background:rgba(127,127,127,.08);border-radius:10px 10px 0 0;padding:8px 16px;font-weight:600}
.stTabs [aria-selected="true"]{background:linear-gradient(135deg,rgba(91,108,255,.22),rgba(0,201,167,.22))}
.hero{background:linear-gradient(120deg,#1e3c72 0%,#2a5298 45%,#00a896 100%);border-radius:20px;padding:22px 28px;
      color:#fff;box-shadow:0 10px 28px rgba(30,60,114,.25);margin-bottom:16px}
.hero.bull{background:linear-gradient(120deg,#0b4f43 0%,#118a74 50%,#2ec4a6 100%)}
.hero.bear{background:linear-gradient(120deg,#5a1218 0%,#a82a32 55%,#e0614f 100%)}
.hero .title{font-size:2.05rem;font-weight:800;line-height:1.15;margin:0 0 4px}
.hero .sub{opacity:.9}
.hero .chips{margin-top:14px;display:flex;flex-wrap:wrap;gap:8px}
.chip{background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.28);border-radius:999px;padding:4px 12px;font-size:.88rem}
.pill{display:inline-block;padding:2px 10px;border-radius:999px;font-weight:700;font-size:.82rem;vertical-align:middle}
.pill.up{background:rgba(38,166,154,.18);color:#16a085}
.pill.down{background:rgba(239,83,80,.18);color:#e5484d}
.pill.flat{background:rgba(127,127,127,.18)}
.tk{font-weight:800;font-size:1.15rem}
.tkname{opacity:.65;font-size:.8rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.price{font-size:1.4rem;font-weight:750;font-variant-numeric:tabular-nums;margin-top:2px}
.rsitxt{font-size:.75rem;opacity:.75}
.rsibar{height:6px;border-radius:3px;position:relative;margin:5px 0 2px;
        background:linear-gradient(90deg,#26a69a 0%,#26a69a 30%,#f2c14e 30%,#f2c14e 70%,#ef5350 70%,#ef5350 100%)}
.rsibar i{position:absolute;top:-4px;width:4px;height:14px;border-radius:2px;background:currentColor;margin-left:-2px}
.sig{border-radius:12px;padding:10px 14px;margin:6px 0;border-left:5px solid}
.sig.bull{background:rgba(38,166,154,.11);border-color:#26a69a}
.sig.bear{background:rgba(239,83,80,.11);border-color:#ef5350}
.sig.info{background:rgba(91,108,255,.11);border-color:#5b6cff}
.badge{display:inline-block;padding:2px 9px;border-radius:6px;font-size:.74rem;font-weight:700;color:#fff}
.badge.bull{background:#1f9d8b}.badge.bear{background:#e5484d}.badge.neutral{background:#7d8a96}.badge.momo{background:#5b6cff}
.newsimg{width:100%;border-radius:10px;aspect-ratio:4/3;object-fit:cover;display:block}
.newsph{width:100%;border-radius:10px;aspect-ratio:4/3;display:flex;align-items:center;justify-content:center;
        color:#fff;font-weight:800;font-size:1.3rem;background:linear-gradient(135deg,#5b6cff,#00c9a7)}
.tick{display:inline-block;background:rgba(91,108,255,.15);color:#5b6cff;border-radius:6px;padding:1px 7px;
      font-size:.74rem;font-weight:700;margin-right:4px}
.brand{font-weight:900;font-size:1.55rem;line-height:1.2}
.brand span{background:linear-gradient(135deg,#5b6cff,#00c9a7);-webkit-background-clip:text;background-clip:text;color:transparent}
.sect{font-weight:800;font-size:1.2rem;margin:18px 0 6px}
</style>
""", unsafe_allow_html=True)


def pill(v: float, suffix: str = "%") -> str:
    cls = "up" if v > 0 else "down" if v < 0 else "flat"
    arrow = "▲" if v > 0 else "▼" if v < 0 else "•"
    return f'<span class="pill {cls}">{arrow} {v:+.2f}{suffix}</span>'


def style_fig(fig: go.Figure, height: int | None = None) -> go.Figure:
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="-apple-system, Helvetica Neue, Arial, sans-serif"))
    if height:
        fig.update_layout(height=height)
    fig.update_xaxes(gridcolor="rgba(127,127,127,.15)", zeroline=False)
    fig.update_yaxes(gridcolor="rgba(127,127,127,.15)", zeroline=False)
    return fig


def sparkline(close: pd.Series) -> go.Figure:
    c = close.tail(30)
    colr = UP if c.iloc[-1] >= c.iloc[0] else DOWN
    lo, hi = c.min(), c.max()
    pad = (hi - lo) * 0.08 or 1
    fig = go.Figure(go.Scatter(y=c.values, mode="lines", line=dict(color=colr, width=2.2),
                               fill="tozeroy", fillcolor=colr + "26", hoverinfo="skip"))
    fig.update_layout(height=64, margin=dict(l=0, r=0, t=0, b=0), showlegend=False,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      xaxis=dict(visible=False), yaxis=dict(visible=False, range=[lo - pad, hi + pad]))
    return fig


def signal_card(level: str, text: str) -> str:
    icon = {"bull": "📈", "bear": "📉", "info": "💡"}[level]
    return f'<div class="sig {level}">{icon} {text}</div>'


STATIC = {"displayModeBar": False, "staticPlot": True}
KIND_OF = {p["name"]: p["kind"] for p in learn.PATTERNS}


def kind_class(kind: str) -> str:
    return "bull" if kind.startswith("Bullish") else "bear" if kind.startswith("Bearish") else "neutral"


def pattern_badge(name: str) -> str:
    return f'<span class="badge {kind_class(KIND_OF.get(name, ""))}">{name}</span>'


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


def news_card(n: dict, key: str) -> None:
    with st.container(border=True, key=key):
        img_col, txt_col = st.columns([1, 4])
        with img_col:
            if n.get("thumb"):
                st.markdown(f'<img class="newsimg" src="{n["thumb"]}" alt="">', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="newsph">{n["tickers"][0]}</div>', unsafe_allow_html=True)
        with txt_col:
            st.markdown(f"**[{n['title']}]({n['url']})**")
            st.markdown("".join(f'<span class="tick">{t}</span>' for t in n["tickers"]) +
                        f' <small style="opacity:.7">{n["provider"]} · {ago(n["time"])}</small>', unsafe_allow_html=True)
            if n["summary"]:
                st.caption(n["summary"][:260] + ("…" if len(n["summary"]) > 260 else ""))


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
    st.markdown('<div class="brand">📈 <span>Day-Trading Desk</span></div>', unsafe_allow_html=True)
    status = data.market_status()
    dot = "🟢" if status.startswith("Open") else "🟠" if status.startswith("Pre") else "⚪"
    st.markdown(f"{dot} **{status}**")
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
    if missing:
        st.warning(f"No data for: {', '.join(missing)}. Check the ticker symbols.")

    spy = snaps.get("SPY") or (data.snapshot("SPY", daily["SPY"]) if "SPY" in daily else None)
    vix = daily.get("^VIX")
    regime, why = data.market_regime(spy) if spy else ("Mixed", "")
    hero_cls = {"Uptrend": "bull", "Downtrend": "bear"}.get(regime, "")
    regime_icon = {"Uptrend": "🟢", "Downtrend": "🔴", "Mixed": "🟡"}[regime]
    chips = [f"{dot} {data.market_status()}", f"{regime_icon} Regime: {regime}"]
    if spy:
        chips.append(f"S&P 500 (SPY) {spy['Change %']:+.2f}% today")
    if vix is not None:
        chips.append(f"VIX {vix['Close'].iloc[-1]:.1f}: {data.vix_read(vix['Close'].iloc[-1]).split(':')[0].rstrip('.')}")
    st.markdown(f"""<div class="hero {hero_cls}">
        <div class="title">Market brief · {dt.datetime.now(data.NY):%A, %B %d}</div>
        <div class="sub">{why}</div>
        <div class="chips">{''.join(f'<span class="chip">{c}</span>' for c in chips)}</div></div>""",
                unsafe_allow_html=True)

    # ---- fear gauge + macro tiles
    g_col, m_col = st.columns([1.1, 2.4])
    with g_col:
        if vix is not None and len(vix) > 1:
            v_now, v_prev = vix["Close"].iloc[-1], vix["Close"].iloc[-2]
            gauge = go.Figure(go.Indicator(
                mode="gauge+number+delta", value=v_now,
                delta={"reference": v_prev, "increasing": {"color": DOWN}, "decreasing": {"color": UP}},
                title={"text": "VIX fear gauge"},
                gauge={"axis": {"range": [0, 50]}, "bar": {"color": "#34495e", "thickness": 0.28},
                       "steps": [{"range": [0, 15], "color": "rgba(38,166,154,.55)"},
                                 {"range": [15, 20], "color": "rgba(242,193,78,.45)"},
                                 {"range": [20, 30], "color": "rgba(245,140,60,.55)"},
                                 {"range": [30, 50], "color": "rgba(239,83,80,.6)"}]}))
            st.plotly_chart(style_fig(gauge, 250).update_layout(margin=dict(l=25, r=25, t=50, b=5)),
                            use_container_width=True, config=STATIC, key="vix_gauge")
            st.caption(data.vix_read(v_now))
    with m_col:
        macro = [(s, v) for s, v in data.MACRO.items() if s != "^VIX"]
        for row in (macro[:3], macro[3:]):
            cols = st.columns(3)
            for col, (sym, (label, helptext)) in zip(cols, row):
                df = daily.get(sym)
                if df is None or len(df) < 2:
                    col.metric(label, "n/a")
                    continue
                last, prev = df["Close"].iloc[-1], df["Close"].iloc[-2]
                col.metric(label, f"{last:,.2f}", f"{(last / prev - 1) * 100:+.2f}%", help=helptext,
                           delta_color="inverse" if sym == "^TNX" else "normal")
        st.caption("Rising yields and a rising dollar tend to pressure growth and tech stocks. "
                   "Bitcoin often moves with risk appetite.")

    # ---- watchlist cards
    st.markdown('<div class="sect">Your watchlist</div>', unsafe_allow_html=True)
    items = list(snaps.values())
    for r0 in range(0, len(items), 5):
        cols = st.columns(5)
        for col, s in zip(cols, items[r0:r0 + 5]):
            t = s["Ticker"]
            rsi_v = s["RSI(14)"]
            with col.container(border=True):
                st.markdown(f"""<div class="tk">{t} {pill(s['Change %'])}</div>
                    <div class="tkname">{data.DEFAULT_WATCHLIST.get(t, '&nbsp;')}</div>
                    <div class="price">${s['Price']:,.2f}</div>""", unsafe_allow_html=True)
                st.plotly_chart(sparkline(s["_d"]["Close"]), use_container_width=True, config=STATIC, key=f"spark_{t}")
                trend_icon = {"Uptrend": "↗", "Downtrend": "↘"}.get(s["Trend"], "→")
                st.markdown(f"""<div class="rsitxt">RSI {rsi_v:.0f} · {trend_icon} {s['Trend']} · vol {s['Rel. volume']:.1f}×</div>
                    <div class="rsibar"><i style="left:{min(max(rsi_v, 0), 100):.0f}%"></i></div>""",
                            unsafe_allow_html=True)
    st.caption("The mini chart is the last 30 days. The bar shows RSI: green = oversold (<30), yellow = neutral, "
               "red = overbought (>70). Vol = today's volume vs normal.")

    # ---- heatmap + movers
    if items:
        h_col, b_col = st.columns([1.6, 1])
        with h_col:
            weights = [float(s["_d"]["Close"].iloc[-1] * s["_d"]["Volume"].tail(20).mean()) for s in items]
            tm = go.Figure(go.Treemap(
                labels=[s["Ticker"] for s in items], parents=[""] * len(items), values=weights,
                customdata=[s["Change %"] for s in items],
                marker=dict(colors=[s["Change %"] for s in items], cmid=0, cmin=-3, cmax=3,
                            colorscale=[[0, "#c0392b"], [0.5, "#3b4a57"], [1, "#16a085"]]),
                texttemplate="<b>%{label}</b><br>%{customdata:+.2f}%", textfont=dict(size=18, color="#fff"),
                hovertemplate="%{label}: %{customdata:+.2f}%<extra></extra>"))
            st.plotly_chart(style_fig(tm, 330).update_layout(margin=dict(l=0, r=0, t=36, b=0),
                                                             title="Heatmap (tile size = dollars traded)"),
                            use_container_width=True, config={"displayModeBar": False}, key="heatmap")
        with b_col:
            srt = sorted(items, key=lambda s: s["Change %"])
            bars = go.Figure(go.Bar(x=[s["Change %"] for s in srt], y=[s["Ticker"] for s in srt], orientation="h",
                                    marker_color=[UP if s["Change %"] >= 0 else DOWN for s in srt],
                                    text=[f"{s['Change %']:+.2f}%" for s in srt], textposition="outside"))
            st.plotly_chart(style_fig(bars, 330).update_layout(margin=dict(l=0, r=30, t=36, b=0), title="Today's change"),
                            use_container_width=True, config={"displayModeBar": False}, key="movers")

        with st.expander("📋 Full data table"):
            tbl = pd.DataFrame([{k: v for k, v in s.items() if not k.startswith("_")} for s in items]).set_index("Ticker")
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
                       "**Trend** compares price with its 50- and 200-day averages.")

    # ---- signals
    st.markdown('<div class="sect">What to watch today</div>', unsafe_allow_html=True)
    notes = [n for s in snaps.values() for n in data.signals(s)]
    if notes:
        st.markdown("".join(signal_card(lvl, txt) for lvl, txt in notes), unsafe_allow_html=True)
    else:
        st.markdown(signal_card("info", "No unusual signals on your watchlist right now: a quiet tape. "
                                        "Quiet days are fine days to not trade."), unsafe_allow_html=True)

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
        tcls = "bull" if s["Change %"] > 0 else "bear" if s["Change %"] < 0 else ""
        st.markdown(f"""<div class="hero {tcls}"><div class="title">{tk} · ${s['Price']:,.2f}</div>
            <div class="sub">{data.DEFAULT_WATCHLIST.get(tk, '')}</div>
            <div class="chips"><span class="chip">{s['Change %']:+.2f}% today</span>
            <span class="chip">Gap {s['Gap %']:+.2f}%</span><span class="chip">{s['Trend']}</span>
            <span class="chip">{s['From 52w high %']:+.1f}% from 52-week high</span></div></div>""",
                    unsafe_allow_html=True)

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
            st.plotly_chart(style_fig(fig), use_container_width=True, key="intraday_chart")
            last = iv.iloc[-1]
            side = "above" if last["Close"] > last["VWAP"] else "below"
            st.caption(f"Price is **{side} VWAP** ({last['VWAP']:.2f}): "
                       f"{'buyers have had the upper hand today.' if side == 'above' else 'sellers have had the upper hand today.'}")

            pats = learn.detect(iv, lookback=12)
            if pats:
                st.markdown("**Candlestick patterns in the last 12 intraday candles** (read their meaning in the Learn tab):")
                st.markdown(" ".join(f'{pattern_badge(n)} <small>{t:%H:%M}</small>&nbsp;' for t, n in pats[-8:]),
                            unsafe_allow_html=True)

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
        st.plotly_chart(style_fig(fig2), use_container_width=True, key="daily_chart")

        dp = learn.detect(d, lookback=10)
        if dp:
            st.markdown("**Daily candlestick patterns (last 10 sessions):** " +
                        " ".join(f'{pattern_badge(n)} <small>{t:%b %d}</small>&nbsp;' for t, n in dp),
                        unsafe_allow_html=True)
        st.markdown("".join(signal_card(lvl, txt) for lvl, txt in data.signals(s)), unsafe_allow_html=True)

        st.markdown(f'<div class="sect">Latest {tk} news</div>', unsafe_allow_html=True)
        for i, n in enumerate(load_news((tk,))[:6]):
            news_card(n, key=f"dive_{i}")

# ================================================================ NEWS
with tab_news:
    st.header("Latest news for your watchlist")
    with st.spinner("Fetching headlines…"):
        news = load_news(tuple(WATCH))
    pick = st.multiselect("Filter by ticker", WATCH, key="news_filter")
    shown = [n for n in news if not pick or set(pick) & set(n["tickers"])]
    st.caption(f"{len(shown)} headlines, newest first. Source: Yahoo Finance.")
    for i, n in enumerate(shown[:60]):
        news_card(n, key=f"news_{i}")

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
                    st.markdown(f"**{p['name']}** &nbsp;<span class=\"badge {kind_class(p['kind'])}\">{p['kind']}</span>",
                                unsafe_allow_html=True)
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
        lv = go.Figure()
        lv.add_shape(type="rect", x0=0, x1=1, y0=min(stop, entry), y1=max(stop, entry),
                     fillcolor="rgba(239,83,80,.35)", line_width=0)
        lv.add_shape(type="rect", x0=0, x1=1, y0=min(entry, entry + sgn * 3 * per_share),
                     y1=max(entry, entry + sgn * 3 * per_share), fillcolor="rgba(38,166,154,.30)", line_width=0)
        for y, lab, colr in [(stop, f"Stop ${stop:,.2f}  (−${shares * per_share:,.0f})", DOWN),
                             (entry, f"Entry ${entry:,.2f}", "#7d8a96")] + \
                [(entry + sgn * k * per_share, f"{k}R ${entry + sgn * k * per_share:,.2f}  (+${k * shares * per_share:,.0f})", UP)
                 for k in (1, 2, 3)]:
            lv.add_shape(type="line", x0=0, x1=1, y0=y, y1=y, line=dict(color=colr, width=2))
            lv.add_annotation(x=1.02, y=y, text=lab, showarrow=False, xanchor="left", font=dict(color=colr, size=13))
        ys = [stop, entry, entry + sgn * 3 * per_share]
        ypad = (max(ys) - min(ys)) * 0.12
        lv.update_layout(xaxis=dict(visible=False, range=[0, 1.9]),
                         yaxis=dict(title="Price", range=[min(ys) - ypad, max(ys) + ypad]),
                         margin=dict(l=10, r=10, t=36, b=10), title="Risk (red) vs reward (green) on a chart")
        st.plotly_chart(style_fig(lv, 300), use_container_width=True, config={"displayModeBar": False}, key="rr_ladder")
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
            eq = j["pnl"].cumsum()
            ec = go.Figure(go.Scatter(x=list(range(1, len(eq) + 1)), y=eq, mode="lines+markers",
                                      line=dict(color=ACCENT, width=3), fill="tozeroy", fillcolor="rgba(91,108,255,.15)",
                                      marker=dict(color=[UP if v > 0 else DOWN for v in j["pnl"]], size=9)))
            ec.update_layout(title="Equity curve (running P&L)", xaxis_title="Trade #", yaxis_title="$",
                             margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(style_fig(ec, 280), use_container_width=True, config={"displayModeBar": False}, key="equity")
            st.dataframe(j.iloc[::-1], use_container_width=True, hide_index=True)
            if len(j) < 30:
                st.caption(f"{30 - len(j)} more trades before these stats start to mean anything.")
