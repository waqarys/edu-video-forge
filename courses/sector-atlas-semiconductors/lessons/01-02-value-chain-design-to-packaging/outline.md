# Inside the value chain: design, fabrication, packaging

Planned lesson `01-02-value-chain-design-to-packaging` · target length 12 min · voice `own` (series default: Waqar's recorded voice; add "My take" camera scenes like 01-01).
Status: **outline only**. Draft `lesson.yaml` with `uv run evf write sector-atlas-semiconductors 01-02-value-chain-design-to-packaging` (or by hand like 01-01), then `outline.md` is the brief.

## Key points
- Walk one chip through the chain: spec → RTL → EDA verification → tape-out → mask set → wafer fab (hundreds of steps) → wafer sort → dicing → packaging → final test.
- Fabless vs foundry vs IDM (NVIDIA / TSMC / Intel) and why the split happened.
- Chokepoints per step: EDA (Synopsys, Cadence), IP (Arm), lithography (ASML EUV), deposition/etch (Applied, Lam, TEL), materials (wafers, photoresists, gases), advanced packaging (CoWoS-class, HBM stacking).
- Node names vs reality (nm is a marketing label); mature (28-110 nm, Tata-PSMC) vs leading edge.
- Where India can enter first: design, ATMP/OSAT, then mature-node fab.

## Sector Atlas hooks and scene ideas
- Atlas: industries `semiconductors` and `semiconductor_equipment` (GICS 45301020 / 45301010); capex vs revenue for the 10 companies.
- Scene ideas: `concept` with a 6-8 node `diagram`; `dsa` is not suitable; `broll` stills for a wafer-flow diagram.

## Sources to use / verify before scripting
- A neutral explainer on fab process steps (e.g. SIA, SEMI or ASML/Applied educational pages)
- Advanced packaging / HBM share sources (TSMC, SK hynix, Samsung, Micron reports)

Rule for this series: only quote numbers with a source in the outline's Sources section; mark anything approximate; items tagged TO SOURCE / TO VERIFY are not yet checked.
