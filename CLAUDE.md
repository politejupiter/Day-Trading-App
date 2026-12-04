# Day-Trading Desk: notes for Claude

A local Streamlit app (market brief, news, charts, candlestick lessons, risk calculator, journal), installed on the
owner's Mac as `~/Applications/Day-Trading Desk.app`.

## Shipping a change (the owner never reinstalls)
1. Edit `app.py`, `data.py`, `learn.py` and/or `requirements.txt`.
2. **Bump `VERSION`** (e.g. 1.2.0 → 1.2.1). The Mac launcher only updates when this file changes.
3. Test locally: `uv run --python 3.12 --with-requirements requirements.txt streamlit run app.py --server.headless true`.
4. Commit and push to `main`. The owner gets it the next time they quit and reopen the app.

Changes to `macos/launcher.sh` self-update (a new launcher re-runs itself straight away). A changed `macos/icon.png` is
also picked up on update and re-applied to the app and Desktop shortcut. Changes to `install.command` or
`macos/Info.plist` only apply on a fresh install. The updater copies only `app.py`, `data.py`, `learn.py`,
`requirements.txt`, `VERSION` and the icon, so keep app code in those files (no new modules).

## Rules
- The repo is **public**: never commit personal data. The journal lives on the Mac in `~/Documents/Day-Trading Desk/`.
- Data is free Yahoo Finance data via yfinance; keep the "educational, not financial advice" notices.
- The owner is a beginner: explain features in plain language, and keep the risk-management emphasis.
