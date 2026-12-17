"""Where does the 8-digit HTS line (not the 6-digit HS code) decide the US duty rate?

Core library. Reads the USITC HTS JSON export, builds one general-column (MFN) rate per
HTS8 line in chapters 01-97, groups lines by HS6, and flags HS6 subheadings whose
8-digit lines carry different general rates.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

PCT = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*%\s*$")


def parse_general(text: str):
    """Return (kind, value). kind is 'free', 'adval', or 'other' (specific/compound)."""
    t = (text or "").strip()
    if not t:
        return None
    if t.lower() == "free":
        return ("adval", 0.0)
    m = PCT.match(t)
    if m:
        return ("adval", float(m.group(1)))
    return ("other", t)


@dataclass
class HS6Group:
    hs6: str
    lines: dict = field(default_factory=dict)  # hts8 -> (kind, value, raw, description)

    @property
    def n_lines(self):
        return len(self.lines)

    @property
    def all_adval(self):
        return all(v[0] == "adval" for v in self.lines.values())

    @property
    def distinct_rates(self):
        return sorted({v[2].strip().lower() for v in self.lines.values()})

    @property
    def split(self):
        """True when at least two 8-digit lines in this HS6 have different general rates."""
        return len(self.distinct_rates) > 1

    @property
    def adval_rates(self):
        return [v[1] for v in self.lines.values() if v[0] == "adval"]

    @property
    def spread(self):
        """Max minus min ad valorem rate (percentage points) across the HS6's 8-digit lines."""
        r = self.adval_rates
        return (max(r) - min(r)) if len(r) > 1 else 0.0


def load_groups(hts_json: Path) -> dict[str, HS6Group]:
    rows = json.loads(Path(hts_json).read_text())
    groups: dict[str, HS6Group] = {}
    last_desc = ""
    for r in rows:
        digits = r["htsno"].replace(".", "")
        if r.get("description"):
            last_desc = r["description"]
        if len(digits) < 8 or not digits[:2].isdigit() or int(digits[:2]) > 97:
            continue
        parsed = parse_general(r.get("general", ""))
        if parsed is None:
            continue
        hts8 = digits[:8]
        hs6 = digits[:6]
        g = groups.setdefault(hs6, HS6Group(hs6))
        # first rate seen for an HTS8 line wins (8-digit row comes before its 10-digit children)
        g.lines.setdefault(hts8, (parsed[0], parsed[1], r["general"], last_desc))
    return groups


def summarize(groups: dict[str, HS6Group], values: dict[str, float]) -> dict:
    """Count and import-value-weighted stats. values = 2024 US import USD by HS6."""
    n = len(groups)
    multi = [g for g in groups.values() if g.n_lines > 1]
    split = [g for g in groups.values() if g.split]
    split_adval = [g for g in split if g.all_adval]
    total_val = sum(values.get(h, 0.0) for h in groups)
    split_val = sum(values.get(g.hs6, 0.0) for g in split)
    big = [g for g in split_adval if g.spread >= 5.0]
    big_val = sum(values.get(g.hs6, 0.0) for g in big)
    # duty swing if the wrong 8-digit line is picked: value x (max - min rate), ad valorem HS6s only.
    swing = sum(values.get(g.hs6, 0.0) * g.spread / 100.0 for g in split_adval)
    matched = sum(1 for h in groups if h in values)
    top = sorted(split_adval, key=lambda g: values.get(g.hs6, 0.0) * g.spread, reverse=True)[:15]
    return {
        "hs6_total": n,
        "hs6_matched_to_comtrade": matched,
        "hs6_with_multiple_hts8": len(multi),
        "hs6_split": len(split),
        "hs6_split_pct": round(100.0 * len(split) / n, 1),
        "hs6_split_pct_of_multi": round(100.0 * len(split) / len(multi), 1),
        "hs6_split_adval": len(split_adval),
        "hs6_spread_ge5": len(big),
        "max_spread_pts": round(max(g.spread for g in split_adval), 1),
        "import_value_total_usd_bn": round(total_val / 1e9, 1),
        "import_value_split_usd_bn": round(split_val / 1e9, 1),
        "import_value_split_pct": round(100.0 * split_val / total_val, 1),
        "import_value_spread_ge5_usd_bn": round(big_val / 1e9, 1),
        "import_value_spread_ge5_pct": round(100.0 * big_val / total_val, 1),
        "max_duty_swing_usd_bn": round(swing / 1e9, 2),
        "top_by_swing": [
            {
                "hs6": g.hs6,
                "import_usd_bn": round(values.get(g.hs6, 0.0) / 1e9, 2),
                "rates": g.distinct_rates,
                "spread_pts": round(g.spread, 1),
                "swing_usd_mn": round(values.get(g.hs6, 0.0) * g.spread / 100.0 / 1e6, 1),
            }
            for g in top
        ],
    }


def check(groups: dict[str, HS6Group], hs6: str) -> str:
    """Reviewer view: given an HS6 code from document extraction, list the 8-digit options."""
    hs6 = hs6.replace(".", "")[:6]
    g = groups.get(hs6)
    if g is None:
        return f"{hs6}: not found in chapters 01-97"
    head = f"{hs6}: {g.n_lines} HTS8 line(s), " + ("RATE SPLIT, confirm the 8-digit line" if g.split else "one rate, HS6 is enough")
    body = [f"  {k[:4]}.{k[4:6]}.{k[6:8]}  {v[2].strip():<12} {v[3][:70]}" for k, v in sorted(g.lines.items())]
    return "\n".join([head] + body)
