"""Draw the lesson's chart / diagram / stat-card stills (1920x1080 PNG, brand colours) with Pillow only.

Run from the repo root:   uv run python courses/sector-atlas-semiconductors/lessons/01-01-semiconductors-overview/assets/make_charts.py

Each still keeps its content inside x 150..1770, y 90..790. The `broll` scene adds a Ken Burns push (up to 15 %) and a
headline lower-third over the bottom 26 %, so nothing important sits outside that safe area.
Data: atlas_semis.json (Sector Atlas snapshot, see extract_atlas_data.py) + the cited public figures below.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from edu_video_forge.studio.visuals import theme as T            # noqa: E402
from edu_video_forge.studio.visuals.stills import font           # noqa: E402

HERE = Path(__file__).parent
W, H = 1920, 1080
X0, X1, Y0, Y1 = 150, 1770, 90, 790
atlas = json.load(open(HERE / "atlas_semis.json", encoding="utf-8"))
RGB = T.hex_rgb


def F(size, weight="Bold", family=None):
    return font(family or T.DISPLAY, size, weight)


def canvas(title, sub=""):
    im = Image.new("RGB", (W, H), T.INK)
    d = ImageDraw.Draw(im)
    for x in range(0, W, 120):
        d.line([x, 0, x, H], fill=RGB(T.LINE), width=1)
    for y in range(0, H, 120):
        d.line([0, y, W, y], fill=RGB(T.LINE), width=1)
    im = Image.blend(im, Image.new("RGB", (W, H), RGB(T.INK)), 0.72)      # fade the grid back
    d = ImageDraw.Draw(im)
    d.text((X0, Y0), title, font=F(44), fill=T.TEXT)
    if sub:
        d.text((X0, Y0 + 58), sub, font=F(26, "Medium", T.BODY), fill=T.MUTED)
    return im, d


def source(d, text):
    d.text((X0, 728), text, font=F(21, "Medium", T.MONO), fill=T.MUTED)


def save(im, name):
    im.save(HERE / name)
    print("wrote", name)


def rect(d, box, fill, outline=None, r=10):
    d.rounded_rectangle(box, r, fill=fill, outline=outline, width=2 if outline else 0)


def tw(d, text, f):
    return d.textlength(text, font=f)


# ---------------------------------------------------------------- 1. value chain map
def chain():
    im, d = canvas("Who sits where in the chip supply chain", "Equipment, materials and EDA feed every step")
    stages = [
        ("1  DESIGN", "Chip designers · EDA · IP", ["NVIDIA", "AMD", "Broadcom", "Synopsys · Cadence (EDA)", "Arm (IP)"], "India: ~20% of design engineers"),
        ("2  FABRICATION", "Foundries and IDMs", ["TSMC", "Samsung", "Intel", "SMIC", "India: Tata–PSMC (Dholera)"], ""),
        ("3  PACKAGING · TEST", "ATMP / OSAT (assembly)", ["ASE · Amkor", "India: Micron (Sanand)", "India: CG Semi (Sanand)", "India: Kaynes (Sanand)"], ""),
        ("4  DEVICES", "Phones · cars · servers", ["Smartphones", "Cars and EVs", "AI data centres", "Industrial, telecom"], ""),
    ]
    n, gap = len(stages), 36
    cw = (X1 - X0 - gap * (n - 1)) // n
    top, bot = 240, 570
    for i, (h, sub, items, note) in enumerate(stages):
        x = X0 + i * (cw + gap)
        rect(d, [x, top, x + cw, bot], T.SURFACE, T.TEAL if i < 3 else T.LINE)
        d.text((x + 20, top + 18), h, font=F(23), fill=T.TEAL)
        d.text((x + 20, top + 52), sub, font=F(22, "Medium", T.BODY), fill=T.SOFT)
        for k, it in enumerate(items):
            col = T.TEAL_BRIGHT if it.startswith("India") else T.TEXT
            d.text((x + 20, top + 100 + k * 44), it, font=F(24, "SemiBold" if it.startswith("India") else "Medium", T.BODY), fill=col)
        if i < n - 1:
            ax = x + cw + 4
            d.polygon([(ax, (top + bot) // 2 - 16), (ax + gap - 8, (top + bot) // 2), (ax, (top + bot) // 2 + 16)], fill=T.TEAL)
    # equipment & materials bar under stages 1-3
    ex0, ex1 = X0, X0 + 3 * cw + 2 * gap
    rect(d, [ex0, 600, ex1, 700], T.ELEVATED, T.TEAL_DEEP)
    d.text((ex0 + 24, 612), "EQUIPMENT & MATERIALS", font=F(23), fill=T.TEAL)
    d.text((ex0 + 24, 652), "ASML (EUV lithography) · Applied Materials · Lam Research · Tokyo Electron · wafers, gases, chemicals",
           font=F(23, "Medium", T.BODY), fill=T.SOFT)
    for i in range(3):
        cx = X0 + i * (cw + gap) + cw // 2
        d.line([cx, bot, cx, 600], fill=T.TEAL_DEEP, width=3)
    source(d, "Roles and company examples are illustrative, not exhaustive. India items: Government of India (PIB), 2026.")
    save(im, "chain.png")


# ---------------------------------------------------------------- 2. WSTS market
def market():
    im, d = canvas("World chip sales (US$ billion)", "2025 actual vs WSTS Autumn 2026 forecast")
    years = [("2025", 795.6, 230.0, 299.5), ("2026F", 1803.2, 1023.3, 464.5), ("2027F", 2598.6, 1534.8, 690.7)]
    base, scale = 668, 440 / 2598.6
    bw, gx = 250, 90
    x = X0 + 60
    for lab, tot, mem, logic in years:
        other = tot - mem - logic
        y = base
        for val, col in ((mem, T.TEAL), (logic, T.TEAL_DEEP), (other, "#3C4A66")):
            h = val * scale
            d.rectangle([x, y - h, x + bw, y], fill=col)
            y -= h
        d.text((x + bw // 2 - tw(d, f"{tot:,.0f}", F(40)) / 2, y - 56), f"{tot:,.0f}", font=F(40), fill=T.TEXT)
        d.text((x + bw // 2 - tw(d, lab, F(30, "Medium", T.BODY)) / 2, base + 14), lab, font=F(30, "Medium", T.BODY), fill=T.SOFT)
        if lab != "2025":
            ms = mem / tot * 100
            d.text((x + 16, base - mem * scale / 2 - 16), f"Memory {mem:,.0f}", font=F(24, "Bold", T.BODY), fill=T.INK)
        else:
            d.text((x + 16, base - mem * scale / 2 - 14), f"Memory {mem:,.0f}", font=F(20, "Bold", T.BODY), fill=T.INK)
        x += bw + gx
    lx = 1220
    for i, (lab, col) in enumerate((("Memory", T.TEAL), ("Logic", T.TEAL_DEEP), ("Everything else", "#3C4A66"))):
        rect(d, [lx, 250 + i * 50, lx + 28, 278 + i * 50], col, r=4)
        d.text((lx + 44, 248 + i * 50), lab, font=F(26, "Medium", T.BODY), fill=T.SOFT)
    d.text((lx, 430), "Memory: 29% of sales in 2025,", font=F(24, "Medium", T.BODY), fill=T.TEXT)
    d.text((lx, 464), "57% in the 2026 forecast.", font=F(24, "Medium", T.BODY), fill=T.TEXT)
    d.text((lx, 520), "Forecasts, not results.", font=F(24, "Bold", T.BODY), fill=T.TEAL_BRIGHT)
    d.text((lx, 554), "Memory growth is partly price,", font=F(22, "Medium", T.BODY), fill=T.SOFT)
    d.text((lx, 584), "which can reverse.", font=F(22, "Medium", T.BODY), fill=T.SOFT)
    source(d, "WSTS: 2025 actual (Mar 2026), Autumn 2026 forecast (1 Dec 2026). 'Everything else' = total minus memory minus logic.")
    save(im, "market.png")


# ---------------------------------------------------------------- 3. foundry share
def foundry():
    im, d = canvas("Foundry revenue share, Q2 2026", "Top-10 foundries' combined revenue: about US$53.5 billion")
    rows = [("TSMC", 72.5), ("Samsung", 5.9), ("SMIC", 5.4), ("UMC", 3.9), ("All other top-10", 100 - 72.5 - 5.9 - 5.4 - 3.9)]
    y, bh = 250, 62
    for i, (nm, v) in enumerate(rows):
        yy = y + i * (bh + 28)
        d.text((X0, yy + 10), nm, font=F(30, "Medium", T.BODY), fill=T.SOFT)
        w = (X1 - 760) * v / 72.5
        d.rectangle([X0 + 330, yy, X0 + 330 + w, yy + bh], fill=T.TEAL if i == 0 else T.TEAL_DEEP)
        d.text((X0 + 330 + w + 16, yy + 8), f"{v:.1f}%", font=F(34), fill=T.TEXT)
    source(d, "TrendForce, 9 Sep 2026 (via CNA / Focus Taiwan). 'All other' is the remainder of the top-10, our arithmetic.")
    save(im, "foundry.png")


# ---------------------------------------------------------------- 4. Nvidia vs Intel
def nvidia_intel():
    fp = atlas["financials"]
    years = list(range(2018, 2026))
    nv = [fp["nvidia"][str(y + 1)]["revenue"] / 1e9 for y in years]       # Nvidia FY ends late January: FY2019 ~ calendar 2018
    it = [fp["intel"][str(y)]["revenue"] / 1e9 for y in years]
    im, d = canvas("Annual revenue: NVIDIA vs Intel (US$ billion)", "NVIDIA fiscal year ends in late January, so FY2026 is shown as 2025")
    L, R, T_, B = X0 + 60, X1 - 40, 230, 660
    mx = 230.0
    for g in range(0, 250, 50):
        yy = B - (B - T_) * g / mx
        d.line([L, yy, R, yy], fill=T.LINE, width=1)
        d.text((L - 60, yy - 14), str(g), font=F(20, "Medium", T.MONO), fill=T.MUTED)
    px = lambda i: L + 40 + i * (R - L - 80) / (len(years) - 1)
    py = lambda v: B - (B - T_) * v / mx
    for series, col in ((it, T.MUTED), (nv, T.TEAL)):
        pts = [(px(i), py(v)) for i, v in enumerate(series)]
        d.line(pts, fill=col, width=7, joint="curve")
        for p in pts:
            d.ellipse([p[0] - 9, p[1] - 9, p[0] + 9, p[1] + 9], fill=col)
    for i, y in enumerate(years):
        d.text((px(i) - 28, B + 14), str(y), font=F(24, "Medium", T.BODY), fill=T.SOFT)
    d.text((px(7) - 230, py(nv[7]) - 4), f"NVIDIA {nv[7]:.0f}", font=F(30), fill=T.TEAL_BRIGHT)
    d.text((px(7) - 120, py(it[7]) - 46), f"Intel {it[7]:.0f}", font=F(30), fill=T.SOFT)
    d.text((px(0) + 20, py(it[0]) - 62), f"Intel {it[0]:.0f}", font=F(26), fill=T.SOFT)
    d.text((px(0) + 20, py(nv[0]) + 18), f"NVIDIA {nv[0]:.0f}", font=F(26), fill=T.TEAL_BRIGHT)
    i = next(k for k in range(len(years)) if nv[k] > it[k])
    d.text((px(i) - 150, py(nv[i]) - 90), f"NVIDIA passes Intel in {years[i]}", font=F(26, "Bold", T.BODY), fill=T.TEXT)
    source(d, "Sector Atlas snapshot (SEC 10-K filings), exported 28 Oct 2026.")
    save(im, "nvidia_intel.png")
    return {"years": years, "nvidia": nv, "intel": it, "crossover": years[i]}


# ---------------------------------------------------------------- 5. margins
LATEST = {"nvidia": 2026, "broadcom": 2025, "tsmc": 2024, "asml": 2025, "lam_research": 2026, "applied_materials": 2025, "amd": 2025, "intel": 2025}
NAMES = {"nvidia": "NVIDIA (FY26)", "broadcom": "Broadcom (FY25)", "tsmc": "TSMC (2024)", "asml": "ASML (2025)", "lam_research": "Lam Research (FY26)",
         "applied_materials": "Applied Materials (FY25)", "amd": "AMD (2025)", "intel": "Intel (2025)"}


def margins():
    fp = atlas["financials"]
    data = []
    for k, y in LATEST.items():
        r = fp[k][str(y)]
        data.append((NAMES[k], r["gross_profit"] / r["revenue"] * 100, r["operating_income"] / r["revenue"] * 100))
    data.sort(key=lambda t: -t[2])
    im, d = canvas("Where the profit sits: operating margin, latest fiscal year", "Lighter bar = gross margin. Same data source, different business models")
    x0, y, bh = X0 + 360, 220, 38
    sc = (X1 - x0 - 300) / 80
    zero = x0 + 10 * sc
    for i, (nm, gm, om) in enumerate(data):
        yy = y + i * 62
        d.text((X0, yy + 4), nm, font=F(26, "Medium", T.BODY), fill=T.SOFT)
        d.rectangle([zero, yy, zero + gm * sc, yy + bh // 2 - 2], fill=T.TEAL_DEEP)
        x_a, x_b = sorted((zero, zero + om * sc))
        d.rectangle([x_a, yy + bh // 2 + 2, x_b, yy + bh], fill=T.TEAL if om >= 0 else "#FF6B6B")
        d.text((zero + max(gm, om, 0) * sc + 14, yy + 2), f"{om:.0f}%", font=F(28), fill=T.TEXT)
    d.line([zero, y - 10, zero, y + 8 * 62], fill=T.MUTED, width=2)
    source(d, "Sector Atlas snapshot (SEC filings), Oct 2026. Margins computed from reported revenue, gross profit, operating income.")
    save(im, "margins.png")
    return data


# ---------------------------------------------------------------- 6. market cap
def marketcap():
    mc = atlas["market_cap"]
    nm = atlas["companies"]
    data = sorted(((nm[k], v["market_cap_usd"] / 1e9) for k, v in mc.items()), key=lambda t: -t[1])
    im, d = canvas("Market value of the Atlas semiconductor set (US$ billion)", f"Market cap as of {next(iter(mc.values()))['as_of']}")
    x0, y, bh = X0 + 330, 200, 36
    mx = data[0][1]
    for i, (n, v) in enumerate(data):
        yy = y + i * 50
        d.text((X0, yy + 2), n, font=F(25, "Medium", T.BODY), fill=T.SOFT)
        w = max(4, (X1 - x0 - 220) * v / mx)
        d.rectangle([x0, yy, x0 + w, yy + bh], fill=T.TEAL if i == 0 else T.TEAL_DEEP)
        d.text((x0 + w + 14, yy + 2), f"{v:,.0f}", font=F(26), fill=T.TEXT)
    source(d, "Sector Atlas market snapshot, 28 Oct 2026 (Yahoo Finance). Prices move daily; Samsung is the whole group, not only chips.")
    save(im, "marketcap.png")
    return data


# ---------------------------------------------------------------- stat cards
def cards(name, title, sub, items, src):
    im, d = canvas(title, sub)
    n = len(items)
    gap = 30
    cw = (X1 - X0 - gap * (n - 1)) // n
    for i, (big, lab, note) in enumerate(items):
        x = X0 + i * (cw + gap)
        rect(d, [x, 240, x + cw, 700], T.SURFACE, T.LINE)
        d.rectangle([x, 240, x + cw, 248], fill=T.TEAL)
        fs = 80 if len(big) <= 6 else 62 if len(big) <= 9 else 50
        d.text((x + 24, 280), big, font=F(fs), fill=T.TEAL_BRIGHT)
        yy = 280 + fs + 40
        for ln in lab.split("\n"):
            d.text((x + 24, yy), ln, font=F(28, "Bold", T.BODY), fill=T.TEXT)
            yy += 38
        yy += 12
        for ln in note.split("\n"):
            d.text((x + 24, yy), ln, font=F(24, "Medium", T.BODY), fill=T.MUTED)
            yy += 33
    source(d, src)
    save(im, name)


def all_cards():
    cards("policy_cards.png", "US industrial policy at a glance", "CHIPS and Science Act, 2022, and what changed since",
          [("$52.7B", "Total CHIPS\nappropriation", "$39B manufacturing\nincentives, $11B research\nand other funds"),
           ("35%", "Investment\ntax credit", "Raised from 25% in 2025.\nFabs must start building\nbefore 31 Dec 2026."),
           ("9.9%", "US government\nstake in Intel", "Aug 2025: $8.9B of grants\nbecame equity at\n$20.47 a share."),
           ("≤ 50%", "H200-class chips\nto China", "Jan 2026 rule: case by\ncase, up to half of US\nvolume, third-party tested.")],
          "CRS R49031 (Jul 2026), CRS R48642, Intel press release (22 Aug 2025), BIS final rule (15 Jan 2026).")
    cards("india_cards.png", "India's semiconductor push in numbers", "Semicon India programme, status as of mid-2026",
          [("12", "Manufacturing\nunits approved", "1 silicon fab, 1 SiC fab,\n1 GaN display fab,\n9 packaging units."),
           ("₹1.64 lakh cr", "Committed\ninvestment", "Across 12 approved units\nunder Semicon 1.0\n(₹76,000 crore scheme)."),
           ("3+", "Plants in commercial\nproduction", "Micron, Kaynes, CG Semi,\nall at Sanand, Gujarat\n(Lok Sabha, Jul 2026)."),
           ("₹1.275 lakh cr", "Semicon 2.0\noutlay", "Approved 15 Jul 2026.\nSix pillars: design,\nmachines, fabs, packaging,\nR&D, talent.")],
          "PIB (15 Jul, 17 Sep 2026); Lok Sabha unstarred question 483 (22 Jul 2026). 1 lakh crore = 1 trillion rupees.")
    cards("env_cards.png", "What a leading-edge fab consumes: TSMC, 2025", "Company-reported figures, plus one independent calculation",
          [("153 L", "Tap water per wafer\nper mask layer", "Down from 161 L in 2024.\n86% of process water\nis recycled."),
           ("31,000 GWh", "Energy used,\nall sites", "93% is bought power.\n20% renewable overall;\n11.5% in Taiwan."),
           ("≈ 9%", "Of Taiwan's\nelectricity", "Independent calculation\n(Silicon Almanac) from\nTSMC + Taiwan data."),
           ("96%", "Fluorinated-gas\nabatement", "Etch and clean gases can\nwarm the air thousands\nof times more than CO₂.")],
          "TSMC 2025 Sustainability Report, via Silicon Almanac 'Power and water'. GWh = gigawatt-hours.")
    cards("efficiency_cards.png", "The other side of the ledger: efficiency and waste", "IEA and UN-backed Global E-waste Monitor",
          [("99%", "Less power per\ncalculation", "A modern AI chip vs a 2008\nmodel, per the IEA."),
           ("2.5–3 yrs", "AI chip efficiency\ndoubling", "Roughly, per the IEA.\nBut total demand is rising."),
           ("415 TWh", "Data-centre\nelectricity, 2024", "About 1.5% of world use.\nIEA base case: ~945 TWh\nby 2030."),
           ("22.3%", "E-waste formally\nrecycled", "62 billion kg made in 2022.\nRate projected to fall\nto 20% by 2030.")],
          "IEA 'Energy and AI' (2025); Global E-waste Monitor 2024 (UNITAR / ITU).")


if __name__ == "__main__":
    chain(); market(); foundry()
    nvidia_intel(); margins(); marketcap()
    all_cards()
