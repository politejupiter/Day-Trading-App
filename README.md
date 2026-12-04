# Day-Trading Desk

A local dashboard that runs on your laptop and opens in your browser. It has five tabs:

- **📊 Market Brief**: market regime (SPY trend), macro gauges (VIX, 10-yr yield, dollar, oil, gold, Bitcoin), your
  10-ticker watchlist with change, gap, relative volume, RSI, trend and ATR, plus plain-English "what to watch today" signals.
- **🔍 Ticker Deep Dive**: intraday candles (1–30 min) with VWAP, EMA 9/21 and the prior day's high and low; a daily chart with
  20/50/200-day averages, RSI and MACD; automatic candlestick-pattern detection; and that ticker's latest news.
- **📰 News**: the latest headlines for the whole watchlist, newest first, filterable by ticker.
- **📚 Learn**: 20 candlestick patterns with drawings, plus indicators, market structure and shifts, risk rules and a pattern quiz.
- **🧮 Risk & Journal**: a position-size calculator (1% risk rule, R targets) and a trade journal saved to `journal.csv`.

Data comes from Yahoo Finance (free, no account or API key). It can be delayed up to 15 minutes, so always check
prices in your broker. **This is an educational tool, not financial advice.**

## Install as a desktop app (Mac, one time)

Open **Terminal** and paste this one line:

```bash
curl -fsSL https://raw.githubusercontent.com/politejupiter/Day-Trading-App/main/install.command | bash
```

It takes about a minute the first time. It builds **Day-Trading Desk.app** in your Applications folder (in your home
folder), puts a **Day-Trading Desk** icon on your Desktop, and opens it. After that, **double-click the Desktop icon**.

**Updates are automatic:** each time you open the app, it checks this repo for a newer `VERSION` and installs it before
starting. To get a change, quit the app and reopen it. The sidebar shows the version you're running.

- **Quit:** press **⏻ Quit Day-Trading Desk** in the sidebar, then close the window.
- **Your trade journal** is saved in `Documents/Day-Trading Desk/journal.csv`, so reinstalling or updating never deletes it.
- **Reinstall from scratch:** run the one-line install command again.
- **Uninstall:** `curl -fsSL https://raw.githubusercontent.com/politejupiter/Day-Trading-App/main/uninstall.command | bash`. Your journal is kept.
- **If it won't start:** the log is at `~/Library/Logs/DayTradingDesk.log`.

The app uses Python 3.12 (installed automatically by [uv](https://docs.astral.sh/uv/)) because your Mac's Python 3.15 is
too new for some of the data libraries.

### Without installing

You can also run it straight from the folder: `bash start.command` (opens in your browser at http://localhost:8501).

## Customise

- Change the watchlist in the sidebar (up to 20 tickers), or edit `DEFAULT_WATCHLIST` in `data.py` to change the default.
- Press **Refresh data now** in the sidebar for fresh prices. Otherwise prices cache for 5 minutes and news for 10.
