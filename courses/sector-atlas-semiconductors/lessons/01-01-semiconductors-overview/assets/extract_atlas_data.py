"""Pull the Semiconductors figures used in lesson 01-01 from a Sector Atlas snapshot (fixtures/snapshot.json).

Usage:  python extract_atlas_data.py /path/to/sector-atlas/fixtures/snapshot.json > atlas_semis.json

Only listed-company financials (SEC EDGAR / Yahoo Finance rows already in the snapshot) are read. Nothing else from the
(private) Sector Atlas repository is copied. Re-run after the Atlas data refresh and re-run make_charts.py.
"""
import json
import sys

SEMIS = ["nvidia", "tsmc", "broadcom", "amd", "intel", "samsung_electronics", "asml", "applied_materials", "lam_research", "tokyo_electron"]
snap = json.load(open(sys.argv[1], encoding="utf-8"))
t = snap["tables"]


def rows(name):
    cols = t[name]["columns"]
    return [dict(zip(cols, r)) for r in t[name]["rows"]]


fp = {}
for r in rows("financial_period"):
    if r["company_id"] in SEMIS:
        fp.setdefault(r["company_id"], {})[r["fiscal_year"]] = {
            k: r[k] for k in ("period_end", "currency", "revenue", "gross_profit", "operating_income", "net_income", "source")}
mc = {r["company_id"]: {"as_of": r["as_of"], "market_cap_usd": r["market_cap_usd"]} for r in rows("market_snapshot") if r["company_id"] in SEMIS}
names = {r["id"]: r["name"] for r in rows("company") if r["id"] in SEMIS}
ind = {r["id"]: {k: r[k] for k in ("name", "gics", "naics", "isic", "trend_keywords")} for r in rows("industry") if r["id"] in ("semiconductors", "semiconductor_equipment")}
sec = [r for r in rows("sector") if r["id"] == "semiconductors"][0]
json.dump({"snapshot_exported_at": snap["exported_at"], "sector": {k: sec[k] for k in ("id", "name", "gics", "naics", "isic", "description", "macro_indicators")},
           "industries": ind, "companies": names, "financials": fp, "market_cap": mc}, sys.stdout, indent=1, ensure_ascii=False)
