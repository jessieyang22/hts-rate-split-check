"""Run the full analysis. Usage: python3 src/run.py  [--check HS6 ...]"""
import csv, json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from hts_split import load_groups, summarize, check

ROOT = pathlib.Path(__file__).resolve().parents[1]

def main(argv):
    groups = load_groups(ROOT / "data/hts_export.json")
    if argv[:1] == ["--check"]:
        for code in argv[1:]:
            print(check(groups, code))
        return
    values = json.loads((ROOT / "data/comtrade_us_imports_2024_hs6.json").read_text())
    s = summarize(groups, values)
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results/summary.json").write_text(json.dumps(s, indent=2))
    with open(ROOT / "results/hs6_table.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["hs6", "n_hts8", "split", "all_ad_valorem", "spread_pts", "rates", "has_2024_us_imports"])
        for h, g in sorted(groups.items()):
            w.writerow([h, g.n_lines, int(g.split), int(g.all_adval), round(g.spread, 2),
                        " | ".join(g.distinct_rates), int(values.get(h, 0.0) > 0)])
    print(json.dumps({k: v for k, v in s.items() if k != "top_by_swing"}, indent=2))
    for t in s["top_by_swing"]:
        print(t)

if __name__ == "__main__":
    main(sys.argv[1:])
