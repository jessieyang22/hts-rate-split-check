# hts-rate-split-check

When does the 6-digit HS code stop being enough to know the US duty rate?

## The startup

[Alchemize](https://tryalchemize.com) (YC Spring 2026, San Francisco) is building an AI-native customs brokerage. Its AI reads commercial invoices and packing lists, prepares the customs entry, and runs checks for missing or conflicting information. Licensed customs brokers then review and file. Sources are the [company site](https://tryalchemize.com), the [YC company page](https://www.ycombinator.com/companies/alchemize), and the [contact page](https://tryalchemize.com/contact).

## The problem

Shipping documents and supplier data usually carry a 6-digit HS code, because that level is shared across countries. The US general (MFN) duty rate is set at the 8-digit HTS line. So the same 6-digit code can carry two or more different rates, and the 8-digit pick hangs on facts like fiber content, weight, or whether a truck is a cab chassis. A document-reading system needs to know which 6-digit codes are safe to pass through and which ones need a broker to confirm the 8-digit line.

## What I built

- `src/hts_split.py` parses the full USITC HTS JSON export, keeps one general-column rate per 8-digit line in chapters 01 to 97, groups lines by HS6, and flags every HS6 whose 8-digit lines carry different rates.
- `src/run.py` weights each HS6 by 2024 US import value and writes `results/summary.json` and `results/hs6_table.csv` (one row per HS6 with its rates and spread).
- `python3 src/run.py --check <HS6>` is the reviewer view. It prints the 8-digit options and rates for any HS6 code an extraction step returns.
- `tests/` has unit tests on small fixtures and a check that every number in this README's Results section matches `results/summary.json`.

Example.

```
$ python3 src/run.py --check 8704.22
870422: 2 HTS8 line(s), RATE SPLIT, confirm the 8-digit line
  8704.22.11  4%           Cab chassis
  8704.22.51  25%          Other
```

## Data

- HTS 2026 Revision 24 (current from December 7, 2026), the full JSON export from [hts.usitc.gov](https://hts.usitc.gov/reststop/exportList?from=0101&to=9999&format=JSON&styles=false). US government work, public domain. Saved in `data/hts_export.json`, refetch with `python3 src/fetch_hts.py`.
- 2024 US imports by HS6 (reporter 842, partner World, flow M) from the [UN Comtrade public preview API](https://comtradeapi.un.org/public/v1/preview/C/A/HS), no key needed. Fetched with `python3 src/fetch_comtrade.py`. The raw file is not committed so Comtrade's terms on bulk redistribution are respected. Only aggregates and the top 15 codes appear in `results/`.

## How to run

```
python3 src/fetch_comtrade.py   # about 2 minutes, writes data/comtrade_us_imports_2024_hs6.json
python3 src/run.py              # writes results/
python3 -m pytest -q tests      # unit tests plus the README number check
```

## Results

- The HTS has 5,612 HS6 subheadings in chapters 01 to 97. 2,102 of them split into more than one 8-digit line.
- In 1,568 HS6 codes (27.9% of all, 74.6% of the ones with more than one line), the 8-digit line changes the general duty rate.
- Weighted by 2024 imports, those codes carry $1,128.7B of $3,228.8B, or 35.0% of US import value.
- 555 HS6 codes have an ad valorem gap of 5 points or more between their 8-digit lines. They carry $238.9B, or 7.4% of import value.
- The widest gap is 37.5 points (footwear, HS6 640192, Free to 37.5%).
- If every ad valorem split code were booked at the wrong end of its range, the duty swing would be at most $36.89B. This is an upper bound, since the real mix inside each HS6 is unknown.

Top codes by most duty at stake (2024 imports times rate gap).

| HS6 | What it is | 2024 imports | Rates in the HS6 | Gap (pts) |
|---|---|---|---|---|
| 611030 | Sweaters, man-made fibers | $4.84B | 6%, 6.3%, 17%, 32% | 26.0 |
| 870422 | Trucks, 5 to 20 tonnes, diesel | $5.20B | 4%, 25% | 21.0 |
| 611020 | Sweaters, cotton | $7.41B | 5%, 16.5% | 11.5 |
| 711590 | Other articles of precious metal | $21.23B | Free, 3%, 3.9%, 4% | 4.0 |
| 420292 | Bags with outer surface of plastic or textile | $4.61B | 3.4% to 20% (7 rates) | 16.6 |

The full ranked list of 15 is in `results/summary.json`.

## What it means for an AI-native brokerage

About 65.0% of import value can pass through on a correct 6-digit code without the duty rate moving. The other 35.0% needs the 8-digit line confirmed, and the 7.4% with gaps of 5 points or more is where a review queue pays for itself. The `--check` view is the kind of thing that could sit next to an extracted invoice line so a broker sees the options at a glance.

## Limits

- General (MFN) column only. Section 301, 232, IEEPA, and other Chapter 99 duties, plus special program rates, are not included. Those add more splits on top of these.
- Specific and compound rates (cents per kg and similar) count as a split when the text differs, but they are left out of point gaps and dollar figures.
- Import values are HS6 totals. Comtrade does not give the 8-digit mix, so the dollar swing is an upper bound, not an estimate of actual misclassification.
- HS6 codes come from the 2026 HTS. Comtrade 2024 data uses HS 2022, which matches, and every HS6 matched a Comtrade query (127 had no reported 2024 imports).
