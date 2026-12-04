#!/bin/bash
# Removes the app and Desktop shortcut. Your trade journal in ~/Documents/Day-Trading Desk is kept.
pkill -f "streamlit run app.py --server.headless true --server.port 8765" 2>/dev/null || true
rm -rf "$HOME/Applications/Day-Trading Desk.app" "$HOME/Desktop/Day-Trading Desk"
echo "Day-Trading Desk removed. Your journal is still in ~/Documents/Day-Trading Desk."
