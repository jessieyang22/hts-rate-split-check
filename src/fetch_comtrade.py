"""Fetch 2024 US import value by HS6 from the UN Comtrade public preview API (no key).

Usage: python3 src/fetch_comtrade.py
Writes data/comtrade_us_imports_2024_hs6.json as {hs6: primaryValue_usd}.
"""
import json, time, subprocess, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
URL = ("https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=842&period=2024"
       "&partnerCode=0&flowCode=M&customsCode=C00&motCode=0&partner2Code=0&cmdCode={codes}")

def main(batch=60):
    codes = [c.strip() for c in (ROOT / "data/hs6_list.txt").read_text().split() if c.strip()]
    out_path = ROOT / "data/comtrade_us_imports_2024_hs6.json"
    out = json.loads(out_path.read_text()) if out_path.exists() else {}
    # codes stored as 0 are re-queried so a failed batch never silently counts as zero imports
    todo = [c for c in codes if not out.get(c)]
    for i in range(0, len(todo), batch):
        chunk = todo[i:i + batch]
        for attempt in range(4):
            try:
                raw = subprocess.run(["curl", "-s", "-m", "60", URL.format(codes=",".join(chunk))],
                                     capture_output=True, text=True, check=True).stdout
                data = json.loads(raw)
                if "data" not in data:  # rate limit or error message, not an empty result
                    raise ValueError(raw[:200])
                break
            except Exception as e:
                print("retry", i, e); time.sleep(5 * (attempt + 1))
        else:
            raise SystemExit("failed batch %d" % i)
        for row in data.get("data", []):
            out[row["cmdCode"]] = row["primaryValue"]
        for c in chunk:
            out.setdefault(c, 0.0)  # no reported imports
        out_path.write_text(json.dumps(out, sort_keys=True))
        print(i + len(chunk), "/", len(todo), flush=True)
        time.sleep(2.5)

if __name__ == "__main__":
    main()
