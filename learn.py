"""Candlestick pattern library, detection, and indicator lessons."""
from __future__ import annotations

import pandas as pd

# Each pattern: candles as (open, high, low, close) on a 0–100 scale; the last `n` are the pattern,
# the rest show the trend that comes before it.
DOWN = [(82, 84, 74, 76), (76, 78, 66, 68), (68, 70, 60, 62)]
UP = [(18, 26, 16, 24), (24, 34, 22, 32), (32, 40, 30, 38)]
FLAT = [(46, 52, 42, 48), (48, 54, 44, 46)]

PATTERNS = [
    {"name": "Doji", "kind": "Indecision", "n": 1, "candles": FLAT + [(50, 60, 40, 50.4)],
     "look": "Open and close are almost equal, so the body is a thin line. Wicks can be any length.",
     "means": "Buyers and sellers fought to a draw. After a strong move it warns the move may be running out of steam.",
     "use": "Not a signal on its own. Wait for the next candle: a strong close in one direction tells you who won. "
            "Variants: dragonfly doji (long lower wick, bullish at bottoms) and gravestone doji (long upper wick, bearish at tops)."},
    {"name": "Spinning Top", "kind": "Indecision", "n": 1, "candles": FLAT + [(47, 60, 38, 52)],
     "look": "Small body in the middle with upper and lower wicks of similar length.",
     "means": "Neither side is in control. Common in pauses and ranges.",
     "use": "Treat it as a 'wait' sign. Mid-trend it usually just means a breather."},
    {"name": "Hammer", "kind": "Bullish reversal", "n": 1, "candles": DOWN + [(56, 59, 40, 58)],
     "look": "After a downtrend: small body near the top, lower wick at least 2× the body, little or no upper wick.",
     "means": "Sellers pushed price down hard, but buyers pushed it all the way back up by the close.",
     "use": "Stronger at support or with high volume. Confirmation: the next candle closes above the hammer's high. "
            "Common stop: just below the hammer's low."},
    {"name": "Inverted Hammer", "kind": "Bullish reversal", "n": 1, "candles": DOWN + [(56, 72, 55, 58)],
     "look": "After a downtrend: small body near the bottom, long upper wick, little lower wick.",
     "means": "Buyers tried to push up. They didn't hold it, but selling pressure is fading.",
     "use": "Weaker than a hammer. Needs a strong green confirmation candle."},
    {"name": "Shooting Star", "kind": "Bearish reversal", "n": 1, "candles": UP + [(41, 56, 38, 39)],
     "look": "After an uptrend: small body near the bottom, long upper wick at least 2× the body.",
     "means": "Buyers pushed up, then sellers slammed it back down. A rejection of higher prices.",
     "use": "Stronger at resistance. Confirmation: the next candle closes below the star's low. Stop above the wick high."},
    {"name": "Hanging Man", "kind": "Bearish reversal", "n": 1, "candles": UP + [(39, 41.5, 26, 41)],
     "look": "Same shape as a hammer, but it appears after an uptrend.",
     "means": "Sellers were able to drive price down a lot during the session: an early warning sign.",
     "use": "Needs bearish confirmation. Many hanging men lead nowhere, so never trade one alone."},
    {"name": "Bullish Engulfing", "kind": "Bullish reversal", "n": 2, "candles": DOWN + [(61, 62, 55, 56), (54, 66, 53, 65)],
     "look": "A red candle, then a bigger green candle whose body completely covers ('engulfs') the red body.",
     "means": "Buyers overpowered the sellers in one session.",
     "use": "One of the more reliable patterns, especially at support with volume. Stop below the low of the green candle."},
    {"name": "Bearish Engulfing", "kind": "Bearish reversal", "n": 2, "candles": UP + [(39, 45, 38, 44), (46, 47, 33, 34)],
     "look": "A green candle, then a bigger red candle whose body engulfs the green body.",
     "means": "Sellers overwhelmed buyers in one session.",
     "use": "Strongest at resistance or after an extended run. Stop above the high of the red candle."},
    {"name": "Piercing Line", "kind": "Bullish reversal", "n": 2, "candles": DOWN + [(62, 63, 46, 47), (44, 58, 43, 57)],
     "look": "A long red candle, then a green candle that opens lower but closes above the middle of the red body.",
     "means": "The opening drop failed and buyers recovered more than half of the previous loss.",
     "use": "Like a softer bullish engulfing. Wants confirmation."},
    {"name": "Dark Cloud Cover", "kind": "Bearish reversal", "n": 2, "candles": UP + [(38, 54, 37, 53), (56, 57, 43, 44)],
     "look": "A long green candle, then a red candle that opens higher but closes below the middle of the green body.",
     "means": "The gap up was sold hard. Buyers are losing control.",
     "use": "The mirror image of the piercing line. Wants confirmation."},
    {"name": "Bullish Harami", "kind": "Bullish reversal", "n": 2, "candles": DOWN + [(64, 65, 46, 47), (50, 56, 49, 54)],
     "look": "A big red candle, then a small green candle whose body sits inside the red body ('harami' = pregnant).",
     "means": "Selling momentum suddenly stalled.",
     "use": "An early, weaker signal. Wait for price to break above the big red candle's midpoint or high."},
    {"name": "Bearish Harami", "kind": "Bearish reversal", "n": 2, "candles": UP + [(36, 55, 35, 54), (51, 52, 45, 47)],
     "look": "A big green candle, then a small red candle inside its body.",
     "means": "Buying momentum stalled.",
     "use": "Weak alone. Confirms if price breaks below the green candle's midpoint or low."},
    {"name": "Morning Star", "kind": "Bullish reversal", "n": 3, "candles": DOWN[:2] + [(64, 65, 48, 49), (46, 48, 42, 45), (47, 62, 46, 61)],
     "look": "Three candles: a long red, a small-bodied candle (the 'star'), then a long green closing above the middle of the first.",
     "means": "Selling → indecision → buyers take over. A full story of a bottom.",
     "use": "One of the more trusted reversal patterns. Stop below the star's low."},
    {"name": "Evening Star", "kind": "Bearish reversal", "n": 3, "candles": UP[:2] + [(36, 52, 35, 51), (54, 58, 53, 55), (53, 54, 38, 39)],
     "look": "A long green, a small-bodied star, then a long red closing below the middle of the first.",
     "means": "Buying → indecision → sellers take over. A full story of a top.",
     "use": "Trusted top pattern. Stop above the star's high."},
    {"name": "Three White Soldiers", "kind": "Bullish continuation / reversal", "n": 3,
     "candles": FLAT + [(40, 48, 39, 47), (45, 55, 44, 54), (52, 62, 51, 61)],
     "look": "Three long green candles in a row, each opening inside the previous body and closing near its high.",
     "means": "Steady, strong buying over three sessions.",
     "use": "Strong momentum. But after three big candles price is often extended; buying the pullback is usually safer than chasing."},
    {"name": "Three Black Crows", "kind": "Bearish continuation / reversal", "n": 3,
     "candles": FLAT + [(62, 63, 54, 55), (57, 58, 47, 48), (50, 51, 40, 41)],
     "look": "Three long red candles in a row, each opening inside the previous body and closing near its low.",
     "means": "Steady, heavy selling.",
     "use": "Bearish momentum. Avoid buying until a reversal pattern appears."},
    {"name": "Bullish Marubozu", "kind": "Bullish momentum", "n": 1, "candles": FLAT + [(40, 62, 40, 62)],
     "look": "A long green candle with no (or tiny) wicks: it opened at the low and closed at the high.",
     "means": "Buyers controlled the entire session.",
     "use": "Shows strength. The candle's midpoint often acts as support on pullbacks."},
    {"name": "Bearish Marubozu", "kind": "Bearish momentum", "n": 1, "candles": FLAT + [(62, 62, 40, 40)],
     "look": "A long red candle with no wicks: it opened at the high and closed at the low.",
     "means": "Sellers controlled the entire session.",
     "use": "Shows weakness. The midpoint often acts as resistance on bounces."},
    {"name": "Tweezer Bottom", "kind": "Bullish reversal", "n": 2, "candles": DOWN + [(58, 59, 44, 46), (46, 57, 44, 56)],
     "look": "Two candles with (nearly) the same low: a red one, then a green one.",
     "means": "Price tested the same level twice and buyers defended it: a mini support level.",
     "use": "Stop just below the shared low."},
    {"name": "Tweezer Top", "kind": "Bearish reversal", "n": 2, "candles": UP + [(40, 56, 39, 54), (54, 56, 42, 43)],
     "look": "Two candles with (nearly) the same high: a green one, then a red one.",
     "means": "Price was rejected at the same level twice: a mini resistance level.",
     "use": "Stop just above the shared high."},
]


def candles_svg(candles, n_highlight: int, width: int = 220, height: int = 150) -> str:
    pad, k = 10, len(candles)
    slot = (width - 2 * pad) / k
    bw = slot * 0.55
    lo = min(c[2] for c in candles) - 2
    hi = max(c[1] for c in candles) + 2
    y = lambda v: pad + (hi - v) / (hi - lo) * (height - 2 * pad)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" '
             f'style="max-width:{width}px;background:#0f1a22;border-radius:6px">']
    x0 = pad + (k - n_highlight) * slot
    parts.append(f'<rect x="{x0 - 3:.1f}" y="3" width="{n_highlight * slot + 6:.1f}" height="{height - 6}" '
                 f'fill="#ffffff" fill-opacity="0.06" stroke="#f2c14e" stroke-dasharray="4 3" rx="4"/>')
    for i, (o, h, l, c) in enumerate(candles):
        cx = pad + i * slot + slot / 2
        col = "#26a69a" if c >= o else "#ef5350"
        if i < k - n_highlight:
            col = "#6b7b86"
        top, bot = y(max(o, c)), y(min(o, c))
        parts.append(f'<line x1="{cx:.1f}" y1="{y(h):.1f}" x2="{cx:.1f}" y2="{y(l):.1f}" stroke="{col}" stroke-width="2"/>')
        parts.append(f'<rect x="{cx - bw / 2:.1f}" y="{top:.1f}" width="{bw:.1f}" height="{max(bot - top, 1.5):.1f}" fill="{col}"/>')
    parts.append("</svg>")
    return "".join(parts)


# ---------------------------------------------------------------- detection

def _parts(r):
    o, h, l, c = r["Open"], r["High"], r["Low"], r["Close"]
    body = abs(c - o)
    rng = max(h - l, 1e-9)
    return o, h, l, c, body, rng, h - max(o, c), min(o, c) - l


def detect(df: pd.DataFrame, lookback: int = 10) -> list[tuple[pd.Timestamp, str]]:
    """Scan the last `lookback` candles for textbook patterns (simple rules, so expect false positives)."""
    if len(df) < 10:
        return []
    found = []
    avg_body = (df["Close"] - df["Open"]).abs().rolling(10).mean()
    start = max(7, len(df) - lookback)
    for i in range(start, len(df)):
        r, p, pp = df.iloc[i], df.iloc[i - 1], df.iloc[i - 2]
        o, h, l, c, body, rng, up, lowr = _parts(r)
        po, ph, pl, pc, pbody, prng, _, _ = _parts(p)
        ppo, _, _, ppc, ppbody, _, _, _ = _parts(pp)
        ab = avg_body.iloc[i - 1] if avg_body.iloc[i - 1] == avg_body.iloc[i - 1] else body
        before = df["Close"].iloc[i - 6]
        downtrend, uptrend = pc < before, pc > before
        names = []
        if body <= 0.1 * rng:
            names.append("Doji")
        elif lowr >= 2 * body and up <= 0.35 * body + 0.05 * rng:
            names.append("Hammer" if downtrend else "Hanging Man" if uptrend else None)
        elif up >= 2 * body and lowr <= 0.35 * body + 0.05 * rng:
            names.append("Inverted Hammer" if downtrend else "Shooting Star" if uptrend else None)
        elif body <= 0.35 * rng and up >= body and lowr >= body:
            names.append("Spinning Top")
        avg_rng = (df["High"] - df["Low"]).iloc[i - 10:i].mean()
        if abs(l - pl) <= 0.05 * avg_rng and pc < po and c > o and downtrend:
            names.append("Tweezer Bottom")
        if abs(h - ph) <= 0.05 * avg_rng and pc > po and c < o and uptrend:
            names.append("Tweezer Top")
        if body >= 0.95 * rng and body > 1.5 * ab:
            names.append("Bullish Marubozu" if c > o else "Bearish Marubozu")
        if pc < po and c > o and c >= po and o <= pc and body > pbody:
            names.append("Bullish Engulfing")
        if pc > po and c < o and c <= po and o >= pc and body > pbody:
            names.append("Bearish Engulfing")
        if pbody > ab and body < 0.5 * pbody and max(o, c) <= max(po, pc) and min(o, c) >= min(po, pc):
            if pc < po and c > o:
                names.append("Bullish Harami")
            elif pc > po and c < o:
                names.append("Bearish Harami")
        if pc < po and c > o and o < pc and c > (po + pc) / 2 and c < po:
            names.append("Piercing Line")
        if pc > po and c < o and o > pc and c < (po + pc) / 2 and c > po:
            names.append("Dark Cloud Cover")
        if ppbody > ab and pbody < 0.35 * ppbody:
            if ppc < ppo and c > o and c > (ppo + ppc) / 2:
                names.append("Morning Star")
            if ppc > ppo and c < o and c < (ppo + ppc) / 2:
                names.append("Evening Star")
        last3 = df.iloc[i - 2:i + 1]
        if (last3["Close"] > last3["Open"]).all() and last3["Close"].is_monotonic_increasing and \
                ((last3["High"] - last3["Close"]) < 0.25 * (last3["High"] - last3["Low"])).all():
            names.append("Three White Soldiers")
        if (last3["Close"] < last3["Open"]).all() and last3["Close"].is_monotonic_decreasing and \
                ((last3["Close"] - last3["Low"]) < 0.25 * (last3["High"] - last3["Low"])).all():
            names.append("Three Black Crows")
        for nm in names:
            if nm:
                found.append((df.index[i], nm))
    return found


# ---------------------------------------------------------------- lessons

INDICATORS = [
    ("Moving averages (SMA / EMA)",
     "The average closing price over N periods, drawn as a line. The EMA weights recent prices more, so it reacts faster.",
     "Price above a rising 50/200-day average = uptrend; below a falling one = downtrend. Intraday, many traders watch the "
     "9 and 21 EMA: price riding above them is strong, losing them is a warning. The 50-day crossing above the 200-day is the "
     "'golden cross'; below is the 'death cross'. They lag, so they confirm trends rather than predict them."),
    ("VWAP (volume-weighted average price)",
     "The average price everyone has paid today, weighted by volume. It resets every morning.",
     "The single most-watched intraday line. Above VWAP = buyers in control today; below = sellers. Institutions use it as a "
     "fair-price benchmark, so price often bounces off it or gets rejected by it. Only meaningful on intraday charts."),
    ("RSI (Relative Strength Index, 14)",
     "Momentum oscillator from 0–100 comparing the size of recent gains to recent losses.",
     "Above 70 = overbought, below 30 = oversold. In strong trends RSI can stay overbought for a long time, so don't short just "
     "because it's above 70. More useful: divergence. Price makes a new high but RSI makes a lower high = momentum fading."),
    ("MACD",
     "The difference between the 12- and 26-period EMAs (MACD line) and its 9-period average (signal line). The histogram is the gap between them.",
     "MACD crossing above the signal line = bullish momentum shift; below = bearish. A shrinking histogram warns momentum is slowing "
     "before price turns. Lags, like moving averages."),
    ("Bollinger Bands",
     "A 20-period average with bands 2 standard deviations above and below.",
     "Bands squeeze together when volatility is low; a squeeze is often followed by a big move. Touching a band is not a signal by "
     "itself; in strong trends price 'walks the band'."),
    ("ATR (Average True Range)",
     "The average size of a candle's full range, including gaps, over 14 periods.",
     "Tells you how much a stock normally moves. Use it to set stops: a stop tighter than about 1 ATR will get hit by normal noise. "
     "Also tells you if a move today is unusual."),
    ("Volume & relative volume",
     "How many shares traded, and how today compares to the average.",
     "Volume confirms moves. A breakout on 2× normal volume is far more trustworthy than one on light volume. Relative volume above "
     "1.5–2× means news or institutions are involved, and that's where day traders find movement."),
    ("VIX (the fear index)",
     "Expected 30-day volatility of the S&P 500, priced from options.",
     "Under 15 = calm; 20–30 = nervous; over 30 = fear. When VIX spikes, swings get bigger and faster, so position size should get smaller."),
]

STRUCTURE = [
    ("Trend: higher highs and higher lows",
     "An uptrend is a series of higher highs (HH) and higher lows (HL). A downtrend is lower highs and lower lows. The trend is intact "
     "until that pattern breaks. The first lower low in an uptrend is the earliest 'market structure shift'."),
    ("Support and resistance",
     "Price levels where buying (support) or selling (resistance) has shown up before: prior day high/low, round numbers, the open, "
     "previous swing points. The more times a level is tested, the more people watch it. Broken resistance often becomes support (and vice versa)."),
    ("Breakouts and fakeouts",
     "A breakout is price closing beyond a key level with volume. A fakeout pokes through then snaps back. Waiting for a candle to "
     "close beyond the level (and ideally a retest) filters out many fakeouts."),
    ("Market structure shift / break of structure",
     "In an uptrend, the shift happens when price breaks below the last higher low. In a downtrend, when it breaks above the last lower high. "
     "This often comes before the moving averages turn, which is why price-action traders watch it."),
    ("Gaps",
     "When a stock opens well above or below the prior close (news, earnings). Gaps often partly 'fill' in the first hour, but strong "
     "gaps on big news can keep running. The first 15–30 minutes are the most volatile: many beginners do better waiting it out."),
    ("Opening range",
     "The high and low of the first 5, 15 or 30 minutes. A break of the opening range with volume is a classic day-trading setup "
     "(opening range breakout), with the opposite side of the range as a natural stop."),
    ("Divergence",
     "Price and an indicator (RSI, MACD) disagree. Price makes a higher high, RSI a lower high = bearish divergence; the reverse is bullish. "
     "An early warning that a move is tiring, not a timing signal."),
]

RISK_RULES = [
    "Risk at most 1% of your account on any single trade. A $2,000 account risks $20 per trade, not $200.",
    "Decide your stop-loss before you enter, and put the order in. A trade without a stop is how small losses become big ones.",
    "Aim for setups where the potential reward is at least 2× the risk (2R). Then you can be wrong more than half the time and still make money.",
    "Set a daily loss limit (for example 3% of the account). Hit it and you're done for the day. Revenge trading is the #1 account killer.",
    "Paper trade or trade tiny size until you have 50+ logged trades and a positive average R. Consistency is shown by a journal, not a feeling.",
    "Avoid the first 15 minutes and the minutes around big news (CPI, Fed decisions, jobs report) until you're experienced.",
    "Know your broker's rules. In the US, margin accounts under $25,000 are limited to 3 day trades per 5 business days (the pattern day trader rule); "
    "Canadian brokers have their own margin rules. Cash accounts avoid this but must wait for trades to settle.",
]

EVENTS = [
    ("FOMC rate decision", "8× a year, 2:00 pm ET. The Fed sets interest rates; markets can swing hard on the decision and press conference."),
    ("CPI (inflation)", "Monthly, 8:30 am ET, usually mid-month. Hotter-than-expected inflation usually hits stocks, especially tech."),
    ("Jobs report (NFP)", "First Friday of the month, 8:30 am ET. Big surprises move the whole market at the open."),
    ("Earnings season", "Mid-January, April, July, October. Big tech reports move QQQ and SPY. Check earnings dates before holding a stock."),
    ("Options expiration (OPEX)", "Third Friday of each month. Can cause odd moves and heavy volume, especially in SPY and QQQ."),
]
