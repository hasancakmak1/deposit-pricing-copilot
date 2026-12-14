"""Entry point for the online demo (Streamlit Community Cloud).

Runs the dashboard with the API inside the same process, so only one app is needed:
    python -m streamlit run streamlit_app.py
"""

import os
import runpy

os.environ.setdefault("API_URL", "inprocess")
runpy.run_module("dashboard.app", run_name="__main__")
