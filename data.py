"""Market data, news and indicator calculations (free Yahoo Finance data via yfinance)."""
from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import yfinance as yf

NY = ZoneInfo("America/New_York")

DEFAULT_WATCHLIST = {
    "SPY": "S&P 500 ETF",
    "QQQ": "Nasdaq-100 ETF",
    "DIA": "Dow Jones ETF",
    "IWM": "Russell 2000 (small caps) ETF",
    "NVDA": "Nvidia",
    "AAPL": "Apple",
    "MSFT": "Microsoft",
    "AMZN": "Amazon",
    "GOOGL": "Alphabet (Google)",
    "META": "Meta Platforms",
}

MACRO = {
    "^VIX": ("VIX", "Fear index: expected S&P 500 volatility"),
    "^TNX": ("10-yr yield", "US 10-year Treasury yield (%)"),
    "DX-Y.NYB": ("US dollar", "Dollar index (DXY)"),
    "CL=F": ("Crude oil", "WTI crude futures ($/bbl)"),
    "GC=F": ("Gold", "Gold futures ($/oz)"),
    "BTC-USD": ("Bitcoin", "Risk-appetite gauge, trades 24/7"),
}


# ---------------------------------------------------------------- fetching

def _clean(df: pd.DataFrame) -> pd.DataFrame:
    cols = [c for c in ["Open", "High", "Low", "Close", "Volume"] if c in df.columns]
    return df[cols].dropna(subset=["Close"])


def fetch_daily(tickers: list[str], period: str = "1y") -> dict[str, pd.DataFrame]:
    raw = yf.download(tickers, period=period, interval="1d", group_by="ticker",
                      auto_adjust=False, progress=False, threads=True)
    out: dict[str, pd.DataFrame] = {}
    for t in tickers:
        try:
            df = raw[t] if isinstance(raw.columns, pd.MultiIndex) else raw
            df = _clean(df)
            if len(df):
                out[t] = df
        except KeyError:
            continue
    return out


def fetch_intraday(ticker: str, interval: str = "5m", period: str = "5d") -> pd.DataFrame:
    df = yf.Ticker(ticker).history(period=period, interval=interval, prepost=False)
    if df.empty:
        return df
    df = _clean(df)
    df.index = df.index.tz_convert(NY)
    return df


def _norm_news(item: dict, ticker: str) -> dict | None:
    c = item.get("content", item)
    title = c.get("title")
    if not title:
        return None
    when = None
    if c.get("pubDate"):
        try:
            when = dt.datetime.fromisoformat(c["pubDate"].replace("Z", "+00:00"))
        except ValueError:
            pass
    elif item.get("providerPublishTime"):
        when = dt.datetime.fromtimestamp(item["providerPublishTime"], tz=dt.timezone.utc)
    url = ((c.get("canonicalUrl") or {}).get("url")
           or (c.get("clickThroughUrl") or {}).get("url")
           or item.get("link"))
    provider = (c.get("provider") or {}).get("displayName") or item.get("publisher") or ""
    thumb = None
    th = c.get("thumbnail") or item.get("thumbnail") or {}
    res = th.get("resolutions") or []
    small = [r for r in res if r.get("tag") == "170x128"]
    thumb = (small[0] if small else (res[0] if res else {})).get("url") or th.get("originalUrl")
    return {
        "ticker": ticker,
        "title": title.strip(),
        "summary": (c.get("summary") or c.get("description") or "").strip(),
        "provider": provider,
        "url": url,
        "time": when,
        "thumb": thumb,
    }


def fetch_news(tickers: list[str], per_ticker: int = 10) -> list[dict]:
    seen: dict[str, dict] = {}
    for t in tickers:
        try:
            items = yf.Ticker(t).news or []
        except Exception:
            items = []
        for it in items[:per_ticker]:
            n = _norm_news(it, t)
            if not n:
                continue
            key = n["title"].lower()
            if key in seen:
                if t not in seen[key]["tickers"]:
                    seen[key]["tickers"].append(t)
                continue
            n["tickers"] = [t]
            seen[key] = n
    epoch = dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)
    return sorted(seen.values(), key=lambda n: n["time"] or epoch, reverse=True)


# ---------------------------------------------------------------- indicators

def rsi(close: pd.Series, n: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - 100 / (1 + rs)


def macd(close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9):
    line = close.ewm(span=fast, adjust=False).mean() - close.ewm(span=slow, adjust=False).mean()
    sig = line.ewm(span=signal, adjust=False).mean()
    return line, sig, line - sig


def atr(df: pd.DataFrame, n: int = 14) -> pd.Series:
    prev = df["Close"].shift()
    tr = pd.concat([df["High"] - df["Low"], (df["High"] - prev).abs(), (df["Low"] - prev).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    c = d["Close"]
    for n in (20, 50, 200):
        d[f"SMA{n}"] = c.rolling(n).mean()
    d["EMA9"] = c.ewm(span=9, adjust=False).mean()
    d["EMA21"] = c.ewm(span=21, adjust=False).mean()
    d["RSI"] = rsi(c)
    d["MACD"], d["MACDsig"], d["MACDhist"] = macd(c)
    d["ATR"] = atr(d)
    mid = c.rolling(20).mean()
    sd = c.rolling(20).std()
    d["BBup"], d["BBlow"] = mid + 2 * sd, mid - 2 * sd
    if "Volume" in d:
        d["VolAvg20"] = d["Volume"].rolling(20).mean()
    return d


def add_vwap(intraday: pd.DataFrame) -> pd.DataFrame:
    d = intraday.copy()
    tp = (d["High"] + d["Low"] + d["Close"]) / 3
    day = d.index.date
    pv = (tp * d["Volume"]).groupby(day).cumsum()
    vol = d["Volume"].groupby(day).cumsum().replace(0, np.nan)
    d["VWAP"] = pv / vol
    d["EMA9"] = d["Close"].ewm(span=9, adjust=False).mean()
    d["EMA21"] = d["Close"].ewm(span=21, adjust=False).mean()
    return d


# ---------------------------------------------------------------- summaries

def snapshot(ticker: str, df: pd.DataFrame) -> dict:
    d = add_indicators(df)
    last, prev = d.iloc[-1], d.iloc[-2]
    hi52, lo52 = d["High"].tail(252).max(), d["Low"].tail(252).min()
    rel_vol = (last["Volume"] / last["VolAvg20"]) if last.get("VolAvg20") else np.nan
    trend = "Uptrend" if last["Close"] > last["SMA50"] > last["SMA200"] else (
        "Downtrend" if last["Close"] < last["SMA50"] < last["SMA200"] else "Mixed")
    return {
        "Ticker": ticker,
        "Price": last["Close"],
        "Change %": (last["Close"] / prev["Close"] - 1) * 100,
        "Gap %": (last["Open"] / prev["Close"] - 1) * 100,
        "Day range": f'{last["Low"]:.2f} – {last["High"]:.2f}',
        "Rel. volume": rel_vol,
        "RSI(14)": last["RSI"],
        "Trend": trend,
        "ATR %": last["ATR"] / last["Close"] * 100,
        "From 52w high %": (last["Close"] / hi52 - 1) * 100,
        "_d": d,
        "_hi52": hi52,
        "_lo52": lo52,
    }


def signals(s: dict) -> list[tuple[str, str]]:
    """Plain-English notes. Level: 'bull', 'bear', 'info'."""
    out: list[tuple[str, str]] = []
    t, d = s["Ticker"], s["_d"]
    r = s["RSI(14)"]
    if r >= 70:
        out.append(("bear", f"{t}: RSI {r:.0f} is overbought. Strong momentum, but stretched; chasing here is risky."))
    elif r <= 30:
        out.append(("bull", f"{t}: RSI {r:.0f} is oversold. Selling may be exhausted; wait for a reversal candle, don't catch the knife."))
    if s["Rel. volume"] == s["Rel. volume"] and s["Rel. volume"] >= 1.5:
        out.append(("info", f"{t}: volume is {s['Rel. volume']:.1f}× its 20-day average. Something is happening; check the news."))
    if abs(s["Gap %"]) >= 1:
        side = "up" if s["Gap %"] > 0 else "down"
        out.append(("info", f"{t}: gapped {side} {abs(s['Gap %']):.1f}% at the open. Gaps often partly fill; watch the first 15–30 minutes."))
    if s["From 52w high %"] > -2:
        out.append(("bull", f"{t}: within 2% of its 52-week high. A breakout level many traders are watching."))
    h = d["MACDhist"].tail(4).values
    if len(h) == 4 and np.sign(h[-1]) != np.sign(h[0]):
        kind = "bullish" if h[-1] > 0 else "bearish"
        out.append(("bull" if kind == "bullish" else "bear", f"{t}: MACD made a {kind} crossover in the last few days (momentum shift)."))
    c = d["Close"]
    for n in (50, 200):
        col = d[f"SMA{n}"]
        if len(c) > 3 and not np.isnan(col.iloc[-1]):
            above_now, above_before = c.iloc[-1] > col.iloc[-1], c.iloc[-4] > col.iloc[-4]
            if above_now != above_before:
                out.append(("bull" if above_now else "bear",
                            f"{t}: just crossed {'above' if above_now else 'below'} its {n}-day moving average (trend shift signal)."))
    return out


def market_regime(spy: dict) -> tuple[str, str]:
    p, d = spy["Price"], spy["_d"].iloc[-1]
    if p > d["SMA50"] and p > d["SMA200"]:
        return "Uptrend", "SPY is above its 50- and 200-day averages. Buyers are in control; long setups tend to work better."
    if p < d["SMA50"] and p < d["SMA200"]:
        return "Downtrend", "SPY is below its 50- and 200-day averages. Rallies tend to get sold; be more careful with longs."
    return "Mixed", "SPY is between its 50- and 200-day averages. Expect choppier, less reliable moves; trade smaller."


def vix_read(v: float) -> str:
    if v < 15:
        return "Calm market: smaller daily swings."
    if v < 20:
        return "Normal volatility."
    if v < 30:
        return "Elevated fear: bigger swings, wider stops needed."
    return "High fear: very volatile; beginners should sit out or size way down."


def market_status(now: dt.datetime | None = None) -> str:
    now = now or dt.datetime.now(NY)
    if now.weekday() >= 5:
        return "Closed (weekend)"
    open_t, close_t = now.replace(hour=9, minute=30, second=0), now.replace(hour=16, minute=0, second=0)
    if now < open_t:
        return f"Pre-market. Opens 9:30 ET (in {int((open_t - now).seconds / 60)} min)"
    if now > close_t:
        return "Closed for the day (after-hours trading only)"
    return f"Open. Closes 16:00 ET (in {int((close_t - now).seconds / 60)} min)"
