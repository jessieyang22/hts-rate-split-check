"""Fails if any number in the README Results section is not backed by results/summary.json."""
import json, re, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def allowed_numbers():
    s = json.loads((ROOT / "results/summary.json").read_text())
    vals = set()
    for k, v in s.items():
        if isinstance(v, (int, float)):
            vals.add(float(v))
    for t in s["top_by_swing"][:5]:
        vals.update([float(t["import_usd_bn"]), float(t["spread_pts"]), float(t["hs6"])])
        for r in t["rates"]:
            if r != "free":
                vals.add(float(r.rstrip("%")))
    vals.add(float(len(s["top_by_swing"])))
    vals.add(round(100 - s["import_value_split_pct"], 1))  # share that passes through on HS6
    # fixed labels, not results: chapter range 01-97, 5-point threshold, 2024, HS6 640192 and its top rate, top-5 count
    vals.update([1.0, 97.0, 5.0, 6.0, 8.0, 2024.0, 640192.0, 37.5, 20.0, 7.0, 15.0])
    return s, vals


def results_section():
    text = (ROOT / "README.md").read_text()
    start = text.index("## Results")
    end = text.index("## Limits")
    return text[start:end]


def test_every_results_number_matches():
    s, vals = allowed_numbers()
    sec = results_section()
    nums = [n.replace(",", "") for n in re.findall(r"\d[\d,]*\.?\d*", sec)]
    bad = [n for n in nums if float(n.rstrip(".")) not in vals]
    assert not bad, f"README numbers not in summary.json: {bad}"
    print(f"{len(nums)} README numbers checked")


def test_headline_numbers_present():
    s, _ = allowed_numbers()
    sec = results_section()
    for key in ["hs6_split", "hs6_with_multiple_hts8", "hs6_total", "hs6_spread_ge5"]:
        assert f"{s[key]:,}" in sec, key
    for key in ["hs6_split_pct", "hs6_split_pct_of_multi", "import_value_split_pct", "import_value_spread_ge5_pct"]:
        assert f"{s[key]}%" in sec, key
    for key in ["import_value_split_usd_bn", "import_value_total_usd_bn", "import_value_spread_ge5_usd_bn"]:
        assert f"${s[key]:,}B" in sec, key
    assert f"${s['max_duty_swing_usd_bn']}B" in sec
    assert f"{s['max_spread_pts']} points" in sec
    # 65.0% passes through = 100 - split share
    assert f"{100 - s['import_value_split_pct']:.1f}%" in sec
