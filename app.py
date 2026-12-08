"""Starts the website. Streamlit Cloud runs this file; the site itself is in PS_4/."""
import runpy
import sys
from pathlib import Path

# Streamlit only re-imports changed files next to this script, so after an update the
# server would keep the old PS_4/site_content.py in memory. Drop it so every run loads
# the current version.
sys.modules.pop("site_content", None)

runpy.run_path(str(Path(__file__).parent / "PS_4" / "app.py"), run_name="__main__")
