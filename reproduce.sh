#!/usr/bin/env bash
# One-command reproduction: data download -> features -> backtest -> robustness -> tests.
set -euo pipefail
cd "$(dirname "$0")"

python3 -m src.data.market --config config/assets.yaml
python3 -m src.data.macro --config config/assets.yaml
python3 -m src.pipeline.build_features --config config/strategy.yaml
python3 -m src.pipeline.run_backtest --config config/strategy.yaml
python3 -m src.pipeline.run_robustness --config config/strategy.yaml
python3 -m src.pipeline.record_paper_signal --config config/strategy.yaml
python3 -m src.reporting.build_report
if [ -d website/public ]; then
  python3 -m src.reporting.export_website_data
fi
python3 -m pytest -q

echo ""
echo "Done. Launch the dashboard with: streamlit run app/streamlit_app.py"
