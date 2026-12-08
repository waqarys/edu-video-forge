# Brand look for the recording set-up (practical_guide)

Palette (brands/practical_guide/brand.yaml): ink navy `#070C18` / `#040B1B`, surface `#0E1524`, teal accent `#2EE8D0`,
text `#F3F6FB`. Fonts: Geist (display), Inter (body), Geist Mono (labels). Logo: `brands/practical_guide/logo.png`,
watermark: `brands/practical_guide/watermark.png`.

**In the pipeline (automatic):** every scene template, the watermark, the PiP border of the cold-open face cam and the
placeholder frame of a "My take" slot use these colours. The PiP geometry (scene 75 % top-left, face 20 % width
bottom-right, teal border) is shared by the ffmpeg composite and the OBS collection, so what you frame in OBS matches
the final layout.

**In OBS (manual, optional):** to put the logo in a corner while recording, add Sources > Image > `brands/practical_guide/logo.png`
and scale it to ~120 px. It is only for your own monitoring; the final watermark is added by the pipeline.

**In CapCut:** the exported clips already carry the brand look. If you add a lower-third for a "My take", use teal
`#2EE8D0` for the accent bar, ink `#070C18` at 85 % for the band, Geist Bold for the name and Inter for the role.
