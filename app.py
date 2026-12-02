"""Starts the website. Streamlit Cloud runs this file; the site itself is in PS_4/."""
import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).parent / "PS_4" / "app.py"), run_name="__main__")
