import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from hts_split import parse_general, load_groups, summarize, check

ROWS = [
    {"htsno": "8704", "description": "Trucks:", "general": ""},
    {"htsno": "8704.22.11", "description": "Cab chassis", "general": "4%"},
    {"htsno": "8704.22.11.00", "description": "Cab chassis", "general": ""},
    {"htsno": "8704.22.51", "description": "Other", "general": "25%"},
    {"htsno": "0101.21.00", "description": "Purebred", "general": "Free"},
    {"htsno": "0101.21.00.10", "description": "Males", "general": ""},
    {"htsno": "0201.10.05.00", "description": "Beef", "general": "26.4%"},
    {"htsno": "0201.10.10", "description": "Beef other", "general": "4.4¢/kg"},
    {"htsno": "9903.01.01", "description": "Ch 99", "general": "The duty provided in the applicable subheading"},
]


def groups(tmp_path):
    p = tmp_path / "hts.json"
    p.write_text(json.dumps(ROWS))
    return load_groups(p)


def test_parse_general():
    assert parse_general("Free") == ("adval", 0.0)
    assert parse_general("6.5% ") == ("adval", 6.5)
    assert parse_general("4.4¢/kg")[0] == "other"
    assert parse_general("") is None


def test_grouping_and_split(tmp_path):
    g = groups(tmp_path)
    assert set(g) == {"870422", "010121", "020110"}  # chapter 99 dropped
    assert g["870422"].split and g["870422"].spread == 21.0
    assert not g["010121"].split and g["010121"].n_lines == 1
    # 10-digit row with a rate counts as its own 8-digit line, specific rate makes a split
    assert g["020110"].split and not g["020110"].all_adval


def test_summarize_weights(tmp_path):
    g = groups(tmp_path)
    s = summarize(g, {"870422": 100e9, "010121": 300e9, "020110": 100e9})
    assert s["hs6_split"] == 2
    assert s["import_value_split_pct"] == 40.0
    assert s["import_value_spread_ge5_pct"] == 20.0
    assert s["max_duty_swing_usd_bn"] == 21.0


def test_check_view(tmp_path):
    out = check(groups(tmp_path), "8704.22")
    assert "RATE SPLIT" in out and "8704.22.51" in out
    assert "one rate" in check(groups(tmp_path), "010121")
