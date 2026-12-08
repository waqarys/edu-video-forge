# Semiconductors explained: the companies, the politics and the environmental cost

Lesson 01-01 of **Sector Atlas Practical Guides: Semiconductors & Compute** (YouTube playlist, The_Practical_Guide).
Target length 14-17 min including the on-camera segments. Voice mode: `own` (Waqar's own recorded voice in OBS, no TTS, no cloned voice); the cold open and five "My take" scenes are `camera` (OBS video).
Source of truth for the video is `lesson.yaml`; `script.md` is generated from it (`scripts/lesson_to_script_md.py`).

## Learning objectives
After this video a viewer can:
1. Name the four steps of the chip value chain and one chokepoint at each (design/EDA, foundry, equipment, packaging).
2. Say who the prominent businesses are and where the profit sits (NVIDIA, TSMC, ASML, Samsung, Intel, Applied, Lam, TEL).
3. Explain, in one sentence each, the CHIPS Act, export controls and India's Semicon 1.0 / 2.0.
4. Explain the talent gap and India's design-vs-fab position.
5. List the main pros and cons of the sector and the direct vs indirect environmental impacts (and the efficiency upside).

## Scene plan (30 scenes: 24 narrated + cold open on camera + 5 "My take" camera scenes)
| # | id | type | voice / camera | what the viewer sees |
|---|---|---|---|---|
| 1 | open | title | camera / pip | Cold open, series kicker, title card with Waqar's face cam in the bottom-right corner (PiP) |
| 2 | agenda | agenda | own | 7 items land on their narration lines |
| 3 | what-is-a-chip | concept | own | 3 bullets + callout |
| 4 | value-chain | concept | own | 2 bullets + 4-node flow diagram (native) |
| 5 | supply-map | broll | own | `assets/chain.png`: who sits where, with India items highlighted |
| 6 | market | broll | own | `assets/market.png`: WSTS 2025 / 2026F / 2027F, memory vs logic vs rest |
| 7 | foundry-share | broll | own | `assets/foundry.png`: TSMC 72.5% |
| 8 | companies | concept | own | names by layer + ASML EUV callout |
| 9 | nvidia-vs-intel | broll | own | `assets/nvidia_intel.png`: revenue lines 2018-2025 (Sector Atlas) |
| 10 | margins | broll | own | `assets/margins.png`: operating margin by company (Sector Atlas) |
| 11 | market-cap | broll | own | `assets/marketcap.png`: Atlas market-cap snapshot |
| 12 | take-companies | facecam | camera / full | Full-frame camera take of Waqar ("My take"); dashed placeholder until `recordings/take-companies.mkv` exists |
| 13 | chips-act | broll | own | `assets/policy_cards.png`: CHIPS $52.7B / 35% ITC / Intel 9.9% / H200 rule |
| 14 | export-controls | concept | own | 3 bullets + callout (ASML China ~20%) |
| 15 | take-politics | facecam | camera / full | Full-frame camera take of Waqar ("My take"); dashed placeholder until `recordings/take-politics.mkv` exists |
| 16 | india-numbers | broll | own | `assets/india_cards.png`: 12 units, ₹1.64 lakh cr, 3+ producing, Semicon 2.0 |
| 17 | india-plants | concept | own | Tata-PSMC, Micron, CG Semi, Kaynes + "approval is not production" |
| 18 | talent | concept | own | 20% of design engineers, 1M shortfall, 85,000 target, C2S |
| 19 | take-india | facecam | camera / full | Full-frame camera take of Waqar ("My take"); dashed placeholder until `recordings/take-india.mkv` exists |
| 20 | pros | concept | own | 4 upsides |
| 21 | cons | concept | own | 4 risks |
| 22 | env-direct | concept | own | water, energy, gases, chemicals |
| 23 | env-numbers | broll | own | `assets/env_cards.png`: TSMC 2025 figures |
| 24 | env-indirect | concept | own | supply chain, use (IEA), end of life (e-waste) |
| 25 | efficiency | broll | own | `assets/efficiency_cards.png`: IEA efficiency, e-waste |
| 26 | take-environment | facecam | camera / full | Full-frame camera take of Waqar ("My take"); dashed placeholder until `recordings/take-environment.mkv` exists |
| 27 | quiz | quiz | own | "Only seller of EUV machines?" |
| 28 | recap | recap | own | 6 checklist points |
| 29 | take-close | facecam | camera / full | Full-frame camera take of Waqar ("My take"); dashed placeholder until `recordings/take-close.mkv` exists |
| 30 | outro | outro | own | subscribe + next-video card |

Scene types are the ones `edu_video_forge/studio/spec.py` supports. The studio has no native chart scene, so charts are
Pillow-drawn 1920x1080 stills (brand palette) shown through `broll` (`clips:`), which adds a slow push and a headline
lower third. Keep any new chart inside x 150-1770, y 90-790 (see `assets/make_charts.py`).

## Content angles covered (overview level; depth comes in later lessons)
* **Prominent businesses:** NVIDIA, AMD, Broadcom (design); TSMC, Samsung, Intel (manufacturing); ASML, Applied Materials, Lam, Tokyo Electron (equipment); Synopsys, Cadence (EDA, named only); India: Tata Electronics + PSMC (Dholera), Micron, CG Semi, Kaynes (all Sanand).
* **Politics and manpower:** US CHIPS Act and the Intel equity stake, export controls to China (Oct 2022 onward, Jan 2026 H200 licensing), India Semicon 1.0 / 2.0, talent shortfall, India ~20% of design engineers.
* **Pros / cons:** two dedicated scenes.
* **Environment, direct:** ultrapure water, electricity, fluorinated gases, PFAS/chemicals. **Indirect:** supply chain, data-centre demand, e-waste. **Benefits:** AI-chip efficiency, recycling gap.

## Sector Atlas data used (repo `waqarys/sector-atlas`, private; only listed-company financials copied)
* Taxonomy: sector `semiconductors` (GICS 453010, NAICS 334413 / 333242, ISIC C261 / C2829) with industries `semiconductors` (45301020; keywords AI chip, GPU, Nvidia, semiconductor shortage) and `semiconductor_equipment` (45301010; EUV lithography, chip fab, ASML). Macro indicators attached: `TX.VAL.TECH.MF.ZS`, `NV.IND.MANF.ZS`; Comtrade `CT.X.8542` (IC exports) exists for later lessons.
* Companies (10): nvidia, tsmc, broadcom, amd, intel, samsung_electronics, asml, applied_materials, lam_research, tokyo_electron. No Indian chip company is in Atlas yet (see open questions).
* Snapshot `fixtures/snapshot.json` exported 2026-10-28: `financial_period` (SEC EDGAR / Yahoo) and `market_snapshot`. Extracted to `assets/atlas_semis.json` by `assets/extract_atlas_data.py`; charts by `assets/make_charts.py`.
* Derived and quoted: NVIDIA FY2026 revenue US$215.9B, op margin 60.4%; Intel 2025 revenue US$52.9B, op margin -4.2%; NVIDIA passes Intel in revenue in the 2023 column (FY2024 US$60.9B vs Intel US$54.2B); TSMC 2024 op margin 45.7%; ASML 2025 34.6%, Lam FY2026 35.3%, Applied FY2025 29.2%, Broadcom FY2025 39.9%, AMD 2025 10.7%; Intel capex US$14.3B-25.8B a year 2018-2025; market caps at 28 Oct 2026.

## Sources (every number in the script)
| Claim in the video | Source |
|---|---|
| Chip sales 2025 US$795.6B (+26.2%); 2026 forecast US$1,803.2B; 2027 US$2,598.6B; memory US$230.0B → US$1,023.3B; logic US$299.5B → US$464.5B | WSTS 2025 results https://www.wsts.org/76/103/Global-Semiconductor-Market-grows-26-in-2025-to-796B ; WSTS Autumn 2026 forecast, 1 Dec 2026 https://www.wsts.org/76/Global-Semiconductor-Market-More-Than-Doubles-to-18T-in-2026-Projected-to-Reach-26T-in-2027 ; table via https://www.vlsi.kr/en/wsts-autumn-2026-forecast-flash-en/ (forecasts, memory partly price-driven) |
| TSMC 72.5% of top-10 foundry revenue in Q2 2026; Samsung 5.9%, SMIC 5.4%, UMC 3.9%; top-10 about US$53.5B | TrendForce 9 Sep 2026 https://www.trendforce.com/presscenter/news/20260909-13225.html ; https://focustaiwan.tw/business/202609090025 |
| ASML only EUV seller; China about 20% of 2026 sales (19% in Q1 2026) | ASML Q4-2025 press conference https://investor.asml.com/static-files/1a730022-11bb-4b92-90f0-cf5a10d7eb8a ; CNBC 17 Jul 2026 https://www.cnbc.com/2026/07/17/us-china-ai-feud-asml-tightrope-sales-geopolitics.html ; Caixin 16 Apr 2026 https://www.caixinglobal.com/2026-04-16/asmls-china-sales-slump-as-export-curbs-bite-102434749.html |
| CHIPS Act US$52.7B total, US$39B manufacturing incentives; ITC 25% → 35% for construction starting before 31 Dec 2026; FY2026 last appropriation year | CRS R49031, 14 Jul 2026 https://www.congress.gov/crs_external_products/R/PDF/R49031/R49031.2.pdf ; https://semiconductorx.com/chips-act-2022.html |
| US 9.9% stake in Intel, US$8.9B, US$20.47 a share | Intel press release 22 Aug 2025 https://www.intc.com/news-events/press-releases/detail/1748/intel-and-trump-administration-reach-historic-agreement-to |
| H200-class chips to China: case-by-case licensing from 15 Jan 2026; conditions incl. third-party testing and China volume ≤ 50% of US volume; controls on advanced chips and tools since Oct 2022 | BIS final rule https://www.federalregister.gov/documents/2026/01/15/2026-00789/revision-to-license-review-policy-for-advanced-computing-commodities ; CRS R48642 https://www.congress.gov/crs-product/R48642 |
| Semicon 1.0 ₹76,000 crore (Dec 2021); 12 approved units, ₹1.64 lakh crore, six states, ~32,000 direct jobs; 24 design projects; 105 start-ups with EDA access | PIB 15 Jul 2026 https://www.pib.gov.in/PressReleasePage.aspx?PRID=2284796&lang=1&reg=20 ; Lok Sabha unstarred Q 483, 22 Jul 2026 https://sansad.in/getFile/lsapps/loksabhaquestions/annex/188/AU483_2k5xlV.pdf |
| Semicon 2.0: approved 15 Jul 2026, ₹1,27,500 crore, six pillars; expected investment ~₹4 lakh crore | PIB 15 Jul 2026 (above); media briefing PDF https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/jul/doc2026715921601.pdf |
| Micron, Kaynes, CG Semi in commercial production | Lok Sabha Q 483 (above); MeitY Secretary, 18 Aug 2026 (via https://labs.techadyant.com/research/entities/three-indian-semiconductor-plants-live-ism-20-approved-semicon-india-2026/) |
| Tata-PSMC Dholera: ₹91,526 crore, 50,000 wafers/month, 50% central support | PIB 5 Mar 2025 https://www.pib.gov.in/PressReleasePage.aspx?PRID=2108602&lang=2&reg=48 ; 300 mm, 28-110 nm: https://www.tataelectronics.com/semiconductor-foundry |
| Dholera timing: trial wafers targeted Dec 2026 vs "2028" | https://exceptional.technology/tata-electronics-dholera-semiconductor-fab-india/ (secondary) ; Gujarat deputy CM, CNBC-Awaaz 2 Dec 2026 https://hindi.cnbctv18.com/videos/share-market/gujarat-dholera-tata-semiconductor-fab-plant-2028-harsh-sanghavi-205158.htm |
| Micron Sanand inaugurated 28 Feb 2026; CG Semi G1 OSAT commercial production 4 Jul 2026; Kaynes ramp-up | https://www.pmindia.gov.in/en/news_updates/pm-inaugurates-micron-technologys-semiconductor-assembly-test-and-packaging-atmp-facility-in-sanandgujarat/ ; https://cgsemi.com/newsroom/cg-semi-commences-commercial-production-at-its-g1-osat-facility-in-sanand-gujarat ; https://www.thehindubusinessline.com/info-tech/kaynes-semicon-ramps-up-sanand-plant-with-23-billion-unit-annual-capacity/article71480703.ece |
| India ~20% of global chip design engineers | PIB 25 Jul 2025 https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2148393&lang=1&reg=5 (minister's figure) |
| World 1 million semiconductor professionals short by 2030 | Minister Vaishnaw, IANS 29 Aug 2025 https://ianslive.in/world-to-face-1-million-semiconductor-talent-shortfall-by-2030-india-to-bridge-the-gap--20250829091632 (government-cited estimate) |
| 85,000-engineer target; 68,000+ students trained and 254 designs taped out under Chips to Startup | PIB 15 Sep 2026 https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2310311&lang=1&reg=3 ; PIB 14 Aug 2026 https://www.pib.gov.in/PressReleasePage.aspx?PRID=2299338&lang=1&reg=3 |
| TSMC: 153.3 L tap water per 12-inch wafer per mask layer (161.0 in 2024); 86.2% process water recycled; 30,990 GWh energy, 92.8% electricity; renewables 20.1% global / 11.5% Taiwan; 96% F-gas abatement; 403,167 t CO2e from PFCs; Taiwan 2021 drought | TSMC 2025 Sustainability Report https://esg.tsmc.com/file/public/2025-TSMC-Sustainability-Report-e.pdf , read via Silicon Almanac https://siliconalmanac.com/explainers/power-and-water/ |
| TSMC ≈ 9.2% of Taiwan's electricity | Silicon Almanac's own arithmetic (TSMC total less overseas sites ÷ Taiwan Energy Administration data); TSMC does not publish it. Said as "an independent estimate" |
| Data centres 415 TWh in 2024 (~1.5%), ~945 TWh by 2030 (base case); AI chip efficiency doubling every 2.5-3 years; modern AI chip 99% less power than 2008 | IEA, Energy and AI https://www.iea.org/reports/energy-and-ai/energy-demand-from-ai |
| E-waste 62 billion kg in 2022, 22.3% formally recycled, falling to 20% by 2030 | Global E-waste Monitor 2024 https://ewastemonitor.info/the-global-e-waste-monitor-2024/ |
| PFAS: RAC final / SEAC draft opinions support an EU-wide restriction with targeted derogations (26 Mar 2026); semiconductors are an assessed sector | ECHA https://www.echa.europa.eu/-/echa-supports-pfas-restriction-with-targeted-derogations |

## Marked approximate, qualitative or to re-check before publishing
* **Unsourced / general knowledge (no number):** "tens of billions of transistors", "many of the biggest designers are American", "much of the most advanced capacity sits in Taiwan", TSMC's customers (NVIDIA, AMD, Apple), Intel both designs and makes chips, Dutch restrictions on advanced lithography tools. Add a citation or soften if you want zero unsourced claims.
* **Conflicting government counts:** Lok Sabha (22 Jul 2026) and the 15 Jul PIB release say **three** plants in commercial production; a 17 Sep 2026 PIB explainer says **five**. The script says "at least three".
* **Dholera timing** differs by source (trial wafers around Dec 2026 vs "2028"); the script reports both and takes no side.
* **WSTS 2026/2027 are forecasts**, and memory growth is partly price. **Market caps** are the 28 Oct 2026 snapshot; update from Atlas before publishing. **Samsung Electronics** is the whole group (phones etc.), not only chips.
* **Fiscal years:** NVIDIA FY ends late January (FY2026 = year to 25 Jan 2026, plotted as 2025); Broadcom, Applied, Lam have their own year ends; TSMC margin is 2024 (2025 not yet in the Atlas snapshot).
* **IEA figures** come from its 2025 report; check whether a 2026 update changes them. TSMC figures were read via a secondary site that cites the report; check the PDF page numbers before print.
* The "chokepoint" margin pattern and "design is India's edge, fab operations is the gap" are **analysis**, not sourced facts.

## Production notes
* Pronunciations: lines with TSMC, ASML, EUV, PFAS, OSAT/ATMP, H200 carry a `say:` override (spelled-out letters). It only affects a TTS placeholder; Waqar reads these naturally, and captions use the written text.
* On-camera segments: cold open (`open`, PiP) and `take-companies`, `take-politics`, `take-india`, `take-environment`, `take-close` (full frame). Anchors + talking points are in `recording_pack/shot_list.md`; the workflow is in `../../RECORDING_WORKFLOW.md`.
* Chart stills are regenerated with `uv run python courses/sector-atlas-semiconductors/lessons/01-01-semiconductors-overview/assets/make_charts.py`.
* Run: `uv run evf prep <lesson>` then `uv run evf all <lesson>` (own voice: put recordings in `voice/` and `recordings/` first; see `../../RECORDING_WORKFLOW.md`).

## Where the depth goes (later lessons, see their outline.md)
Value chain → 01-02; each company group → 02-0x; CHIPS Act and export controls → 03-0x; India → 04-0x; talent → 05-01; environment → 06-0x; reading Atlas financials → 07-0x.
