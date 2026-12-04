#!/bin/bash
# Double-click (or run `bash start.command`) to open the Day-Trading Desk in your browser.
cd "$(dirname "$0")" || exit 1
export PATH="$HOME/.local/bin:$PATH"
if ! command -v uv >/dev/null 2>&1; then
  echo "First run: installing uv (a small Python manager from astral.sh)..."
  curl -LsSf https://astral.sh/uv/install.sh | sh || { echo "Could not install uv. See README.md."; exit 1; }
  export PATH="$HOME/.local/bin:$PATH"
fi
echo "Starting Day-Trading Desk (first launch downloads Python 3.12 and libraries, ~1 minute)..."
exec uv run --python 3.12 --with-requirements requirements.txt streamlit run app.py --server.headless false
