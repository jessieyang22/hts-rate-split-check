"""Download the full HTS (chapters 01-99) JSON export from USITC. Usage: python3 src/fetch_hts.py"""
import pathlib, subprocess
ROOT = pathlib.Path(__file__).resolve().parents[1]
URL = "https://hts.usitc.gov/reststop/exportList?from=0101&to=9999&format=JSON&styles=false"
subprocess.run(["curl", "-s", "-m", "180", "-o", str(ROOT / "data/hts_export.json"), URL], check=True)
print("saved data/hts_export.json")
