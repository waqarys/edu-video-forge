# Narration teleprompter — Semiconductors explained: the companies, the politics and the environmental cost

Read in **large chunks**: one bullet = one narration line = one animation beat in the video.
Leave about **1 second of silence between lines** and 2 seconds at the end of a scene. Fluffed a line? Pause, then read that line again; the aligner keeps the last good read.

Save **one file per scene** with the name in the scene header (recommended), or record everything in one go and save it as `voice/take.wav` (the camera takes are separate files either way). OBS records `.mkv`; convert audio-only takes with `ffmpeg -i take.mkv -vn -ac 1 -ar 48000 voice/<scene id>.wav` (see file_map.md).

## 01 · open · CAMERA · cold open (face cam pip)
**Save as:** `recordings/open.mkv`  ·  ~29 s spoken

- **`open_L01`**  Every phone, every car and every AI model runs on chips made by a handful of companies in a handful of places.
- **`open_L02`**  That concentration makes chips a business story, a political story and an environmental story, all at once.
- **`open_L03`**  I'm Waqar, and this is the first Sector Atlas Practical Guide on semiconductors and compute.
- **`open_L04`**  We will keep it practical: who does what, who holds the leverage, and what it really costs.

## 02 · agenda · VOICE-OVER · own voice, audio only
**Save as:** `voice/agenda.wav`  ·  ~23 s spoken

- **`agenda_L01`**  First, how a chip gets made, and who sits at each step.
- **`agenda_L02`**  Second, the companies that matter.
- **`agenda_L03`**  Third, who actually earns the profit.
- **`agenda_L04`**  Fourth, politics: subsidies and export controls.
- **`agenda_L05`**  Fifth, India's push to build a chip industry.
- **`agenda_L06`**  Sixth, the people problem: there are not enough engineers.
- **`agenda_L07`**  And last, the pros, the cons, and the environmental bill.

## 03 · what-is-a-chip · VOICE-OVER · own voice, audio only
**Save as:** `voice/what-is-a-chip.wav`  ·  ~23 s spoken

- **`what-is-a-chip_L01`**  A semiconductor chip is a circuit etched onto a thin slice of silicon, called a wafer.
- **`what-is-a-chip_L02`**  There are three big families. Logic chips compute, memory chips store, and analog chips handle power and signals.
- **`what-is-a-chip_L03`**  A single modern processor can hold tens of billions of transistors.
- **`what-is-a-chip_L04`**  Take chips away and phones, cars, hospitals and data centres simply stop.

## 04 · value-chain · VOICE-OVER · own voice, audio only
**Save as:** `voice/value-chain.wav`  ·  ~40 s spoken

- **`value-chain_L01`**  A chip passes through four steps, and usually through several countries.
- **`value-chain_L02`**  And almost every step has a chokepoint, a place where one or two firms hold the keys.
- **`value-chain_L03`**  Step one is design. NVIDIA, AMD and Broadcom design chips, using software from firms like Synopsys and Cadence.
- **`value-chain_L04`**  Step two is fabrication, where foundries such as TSMC, Samsung and Intel print the circuits onto wafers.
- **`value-chain_L05`**  Step three is assembly, test and packaging, often called ATMP or OSAT. This is where India has started.
- **`value-chain_L06`**  Step four is the finished product: a phone, a car, or a rack of AI servers.

## 05 · supply-map · VOICE-OVER · own voice, audio only
**Save as:** `voice/supply-map.wav`  ·  ~38 s spoken

- **`supply-map_L01`**  Zoom out and the map looks like this.
- **`supply-map_L02`**  Many of the biggest designers are American. Fabrication is concentrated in Taiwan, South Korea and, at the older end, China.
- **`supply-map_L03`**  Under all of it sits a layer of equipment makers: ASML in the Netherlands, Applied Materials and Lam Research in the United States, and Tokyo Electron in Japan.
- **`supply-map_L04`**  In Sector Atlas this is one sector with two industries: semiconductors, and semiconductor equipment. We track ten companies across them.
- **`supply-map_L05`**  India shows up in design, and now in packaging, with its first commercial fab under construction.

## 06 · market · VOICE-OVER · own voice, audio only
**Save as:** `voice/market.wav`  ·  ~35 s spoken

- **`market_L01`**  How big is this? The World Semiconductor Trade Statistics group counted 796 billion dollars of chip sales in 2025.
- **`market_L02`**  Its latest forecast, published on the first of December, puts 2026 at 1.8 trillion dollars, and 2027 at 2.6 trillion.
- **`market_L03`**  Notice what drives it. Memory is forecast to pass one trillion dollars in 2026, up from 230 billion.
- **`market_L04`**  WSTS says that reflects demand for AI memory, but also much higher prices.
- **`market_L05`**  So treat these as forecasts. If memory prices fall, the 2027 number falls with them.

## 07 · foundry-share · VOICE-OVER · own voice, audio only
**Save as:** `voice/foundry-share.wav`  ·  ~32 s spoken

- **`foundry-share_L01`**  Now fabrication, the hardest step. In the second quarter of 2026, TSMC took 72.5 percent of revenue among the top ten foundries, a record, according to TrendForce.
- **`foundry-share_L02`**  Samsung, SMIC and UMC share much of the rest, each in single digits.
- **`foundry-share_L03`**  TSMC is a pure-play foundry. It designs nothing for itself; it manufactures for NVIDIA, AMD, Apple and others.
- **`foundry-share_L04`**  That is efficient, and it is a real concentration risk, because much of the most advanced capacity sits in Taiwan.

## 08 · companies · VOICE-OVER · own voice, audio only
**Save as:** `voice/companies.wav`  ·  ~25 s spoken

- **`companies_L01`**  The names to know, by layer. Designers: NVIDIA, Broadcom and AMD.
- **`companies_L02`**  Manufacturers: TSMC, Samsung, and Intel, which both designs and makes its own chips.
- **`companies_L03`**  Equipment: ASML, Applied Materials, Lam Research and Tokyo Electron.
- **`companies_L04`**  ASML deserves a special mention. It is the only company that sells EUV lithography machines, the tools behind the most advanced chips.
- **`companies_L05`**  Today, there is no second source.

## 09 · nvidia-vs-intel · VOICE-OVER · own voice, audio only
**Save as:** `voice/nvidia-vs-intel.wav`  ·  ~27 s spoken

- **`nvidia-vs-intel_L01`**  Look at what happened to two household names.
- **`nvidia-vs-intel_L02`**  In 2018, Intel had 71 billion dollars of revenue and NVIDIA had 12.
- **`nvidia-vs-intel_L03`**  In its fiscal year ended January 2026, NVIDIA's revenue was 216 billion dollars, and Intel's for 2025 was 53 billion.
- **`nvidia-vs-intel_L04`**  NVIDIA passed Intel in 2023, as AI turned GPUs into the chips everyone wanted.
- **`nvidia-vs-intel_L05`**  That data comes from Sector Atlas, straight from the companies' annual filings.

## 10 · margins · VOICE-OVER · own voice, audio only
**Save as:** `voice/margins.wav`  ·  ~29 s spoken

- **`margins_L01`**  Revenue is one thing. Profit is another.
- **`margins_L02`**  NVIDIA's operating margin was about 60 percent. TSMC's was 46 percent in 2024, and Broadcom's about 40.
- **`margins_L03`**  The equipment makers earn roughly 29 to 35 percent: ASML, Lam and Applied Materials.
- **`margins_L04`**  AMD, which is growing fast, earned about 11 percent. Intel, rebuilding its factories, was slightly negative.
- **`margins_L05`**  The pattern is simple. Owning a chokepoint, in design, manufacturing or tools, is what earns the high margins.

## 11 · market-cap · VOICE-OVER · own voice, audio only
**Save as:** `voice/market-cap.wav`  ·  ~20 s spoken

- **`market-cap_L01`**  The stock market agrees. In our 28 October snapshot, NVIDIA was worth 5.3 trillion dollars.
- **`market-cap_L02`**  TSMC was 1.9 trillion, Broadcom 1.6, and Samsung Electronics 1.2.
- **`market-cap_L03`**  ASML, at 637 billion, was worth more than Intel at 493 billion.
- **`market-cap_L04`**  These are snapshots. Prices move every day, so check before you quote them.

## 12 · take-companies · CAMERA · My take (full frame)
**Save as:** `recordings/take-companies.mkv`  ·  ~6 s spoken

_Anchor lines (the aligner looks for these; say them your way):_

- **`take-companies_L01`**  So, my take on all of this.
- **`take-companies_L02`**  The profit really sits at the chokepoints.

_Talking points (prompts only, not a script — improvise between the anchors):_

  - Which number surprised you most: NVIDIA's jump, or TSMC's 72.5 percent foundry share?
  - As an engineer, what does a chokepoint mean in practice? Think supply risk, pricing power.
  - One line on why you care: as a builder, as an investor, as someone in India.

## 13 · chips-act · VOICE-OVER · own voice, audio only
**Save as:** `voice/chips-act.wav`  ·  ~37 s spoken

- **`chips-act_L01`**  Now politics. Governments treat chips as strategic infrastructure.
- **`chips-act_L02`**  The US CHIPS and Science Act of 2022 appropriated 52.7 billion dollars, of which 39 billion was for manufacturing incentives.
- **`chips-act_L03`**  It also created an investment tax credit. A 2025 law raised it from 25 to 35 percent, for fabs that start construction before the end of 2026.
- **`chips-act_L04`**  The policy has shifted. In August 2025, Washington converted 8.9 billion dollars of Intel's grants into a 9.9 percent equity stake.
- **`chips-act_L05`**  Whether Congress extends that tax credit past this year is still an open question.

## 14 · export-controls · VOICE-OVER · own voice, audio only
**Save as:** `voice/export-controls.wav`  ·  ~42 s spoken

- **`export-controls_L01`**  Export controls are the sharpest tool. Since October 2022, the US has restricted advanced AI chips and chipmaking tools going to China.
- **`export-controls_L02`**  Allies such as the Netherlands have restricted exports of advanced lithography tools too.
- **`export-controls_L03`**  The rules are not static. In January 2026 the US moved to case-by-case licensing for NVIDIA's H200 and similar chips, with conditions such as third-party testing and a cap at half of US volumes.
- **`export-controls_L04`**  The business impact is visible. ASML's CFO said China would be around 20 percent of 2026 sales, well below earlier years.
- **`export-controls_L05`**  For investors and engineers alike, policy is now a variable you have to model.

## 15 · take-politics · CAMERA · My take (full frame)
**Save as:** `recordings/take-politics.mkv`  ·  ~6 s spoken

_Anchor lines (the aligner looks for these; say them your way):_

- **`take-politics_L01`**  My take on the politics.
- **`take-politics_L02`**  Chips are now a policy tool, not just a product.

_Talking points (prompts only, not a script — improvise between the anchors):_

  - Is a subsidy race between the US, Europe and Asia good for the industry, or wasteful?
  - Export controls: do they slow China down, or push it to build its own tools faster? Give your honest view.
  - Keep it balanced: say what you think, and what you are unsure about.

## 16 · india-numbers · VOICE-OVER · own voice, audio only
**Save as:** `voice/india-numbers.wav`  ·  ~35 s spoken

- **`india-numbers_L01`**  Now India. The Semicon India programme was approved in December 2021, with 76,000 crore rupees.
- **`india-numbers_L02`**  So far, 12 manufacturing units are approved across six states, with about 1.64 lakh crore rupees of committed investment.
- **`india-numbers_L03`**  At least three, Micron, Kaynes and CG Semi, all in Sanand, Gujarat, are already in commercial production.
- **`india-numbers_L04`**  In July 2026 the cabinet approved Semicon 2.0, with 1.275 lakh crore rupees, adding equipment, materials, research and talent to design and fabs.
- **`india-numbers_L05`**  The government's own target is about 4 lakh crore rupees of investment.

## 17 · india-plants · VOICE-OVER · own voice, audio only
**Save as:** `voice/india-plants.wav`  ·  ~52 s spoken

- **`india-plants_L01`**  The flagship is Tata Electronics' fab at Dholera, built with Taiwan's PSMC, for about 91,500 crore rupees.
- **`india-plants_L02`**  It is planned as a 300 millimetre fab making up to 50,000 wafers a month, on mature 28 to 110 nanometre technology.
- **`india-plants_L03`**  Micron's assembly and test plant in Sanand was inaugurated in February 2026.
- **`india-plants_L04`**  CG Semi began commercial production at its Sanand packaging line in July, and Kaynes is ramping up nearby.
- **`india-plants_L05`**  A reminder: approval is not production, so always check a plant's real status.
- **`india-plants_L06`**  Dholera is advancing, but reports differ on timing. One target is trial wafers around now, while Gujarat's deputy chief minister has said 2028.
- **`india-plants_L07`**  And 28 to 110 nanometres is not the leading edge. It is the workhorse silicon of cars, power electronics and industrial equipment.

## 18 · talent · VOICE-OVER · own voice, audio only
**Save as:** `voice/talent.wav`  ·  ~40 s spoken

- **`talent_L01`**  Chips need people. India says it has nearly 20 percent of the world's chip design engineers.
- **`talent_L02`**  India's electronics minister has warned that the world could be a million semiconductor professionals short by 2030.
- **`talent_L03`**  India's own goal is a pool of 85,000 skilled semiconductor engineers within this decade.
- **`talent_L04`**  Under the Chips to Startup programme, more than 68,000 students have been trained and 254 chip designs taped out.
- **`talent_L05`**  Design is India's edge. Running a fab, with its process engineers and technicians, is the experience it still has to build.
- **`talent_L06`**  That is why Semicon 2.0 has a talent pillar of its own.

## 19 · take-india · CAMERA · My take (full frame)
**Save as:** `recordings/take-india.mkv`  ·  ~6 s spoken

_Anchor lines (the aligner looks for these; say them your way):_

- **`take-india_L01`**  And my take on India.
- **`take-india_L02`**  India's advantage is design talent. The open question is manufacturing.

_Talking points (prompts only, not a script — improvise between the anchors):_

  - From what you have seen, is India moving fast enough? Be specific about one plant or one policy.
  - Talent: are students choosing chip design and fab jobs? What would you tell a student today?
  - Say what you would like to see in the next two or three years.

## 20 · pros · VOICE-OVER · own voice, audio only
**Save as:** `voice/pros.wav`  ·  ~21 s spoken

- **`pros_L01`**  Now the balanced view. The upsides first: demand is structural, from AI to cars to industrial automation.
- **`pros_L02`**  Chokepoint businesses, in design, manufacturing and tools, earn very high margins.
- **`pros_L03`**  Governments are subsidising and protecting the sector, which lowers some risks.
- **`pros_L04`**  And better chips make other industries more efficient, from logistics to medical imaging.

## 21 · cons · VOICE-OVER · own voice, audio only
**Save as:** `voice/cons.wav`  ·  ~28 s spoken

- **`cons_L01`**  Now the downsides. This is a cyclical industry. Memory in particular swings between shortage and glut.
- **`cons_L02`**  Concentration is a risk. Much of the leading edge runs through one foundry and one lithography supplier.
- **`cons_L03`**  Policy can change overnight, as export controls show.
- **`cons_L04`**  Fabs cost billions and take years, so mistakes are expensive. In our data, Intel spent between 14 and 26 billion dollars a year on capital expenditure since 2018.

## 22 · env-direct · VOICE-OVER · own voice, audio only
**Save as:** `voice/env-direct.wav`  ·  ~38 s spoken

- **`env-direct_L01`**  Now the environmental bill, starting with direct impacts. Water first. Wafers are rinsed in ultrapure water between steps.
- **`env-direct_L02`**  Energy next. TSMC used about 31,000 gigawatt-hours in 2025, and an independent estimate puts its Taiwan electricity at around 9 percent of the island's total.
- **`env-direct_L03`**  Then gases. Etch and chamber-clean gases are extremely potent greenhouse gases. TSMC reports 96 percent abatement, and still about 403,000 tonnes of CO2 equivalent from them.
- **`env-direct_L04`**  And chemicals. Chipmaking uses many PFAS, the so-called forever chemicals. In March 2026, European scientific committees backed an EU-wide restriction with targeted exemptions.

## 23 · env-numbers · VOICE-OVER · own voice, audio only
**Save as:** `voice/env-numbers.wav`  ·  ~33 s spoken

- **`env-numbers_L01`**  Here are those numbers side by side.
- **`env-numbers_L02`**  TSMC's tap water per wafer layer fell from 161 to 153 litres, and it recycles about 86 percent of its process water.
- **`env-numbers_L03`**  Water is also local. Taiwan's 2021 drought, which TSMC called the worst in 70 years, led it to truck in reclaimed water.
- **`env-numbers_L04`**  Renewables were 20 percent of TSMC's electricity worldwide, but 11.5 percent in Taiwan, where coal and gas dominate the grid.
- **`env-numbers_L05`**  These are company-reported figures, so look for third-party verification.

## 24 · env-indirect · VOICE-OVER · own voice, audio only
**Save as:** `voice/env-indirect.wav`  ·  ~32 s spoken

- **`env-indirect_L01`**  Indirect impacts sit outside the fab: mining, chemicals and the energy used by suppliers.
- **`env-indirect_L02`**  Then use. The IEA estimates data centres used 415 terawatt-hours in 2024, about 1.5 percent of global electricity, and expects roughly 945 by 2030 in its base case.
- **`env-indirect_L03`**  And end of life. The world generated 62 billion kilograms of e-waste in 2022, and only 22.3 percent was documented as formally collected and recycled.
- **`env-indirect_L04`**  Better chips lower the energy per calculation, but total demand keeps growing.

## 25 · efficiency · VOICE-OVER · own voice, audio only
**Save as:** `voice/efficiency.wav`  ·  ~37 s spoken

- **`efficiency_L01`**  Now the benefits. The IEA says AI chip efficiency has doubled roughly every two and a half to three years.
- **`efficiency_L02`**  A modern AI chip uses 99 percent less power for the same calculation than a 2008 model.
- **`efficiency_L03`**  The IEA also sees AI helping to transform how the energy sector works.
- **`efficiency_L04`**  Recycling is the weak spot. The e-waste monitor projects the formal recycling rate falling to 20 percent by 2030, because e-waste grows faster than recycling.
- **`efficiency_L05`**  So the verdict on the environment is: efficiency is real, but scale is the problem.

## 26 · take-environment · CAMERA · My take (full frame)
**Save as:** `recordings/take-environment.mkv`  ·  ~7 s spoken

_Anchor lines (the aligner looks for these; say them your way):_

- **`take-environment_L01`**  My take on the environmental side.
- **`take-environment_L02`**  Efficiency is real, but so is the scale of the demand.

_Talking points (prompts only, not a script — improvise between the anchors):_

  - Water, power, chemicals: which one worries you most, and why?
  - Is better efficiency enough if total demand keeps growing?
  - What would you like chipmakers to report more openly?

## 27 · quiz · VOICE-OVER · own voice, audio only
**Save as:** `voice/quiz.wav`  ·  ~11 s spoken

- **`quiz_L01`**  Quick check. Which company is the only seller of EUV lithography machines? Pause and think.
- **`quiz_L02`**  ASML, in the Netherlands. It is the only source of EUV machines.

## 28 · recap · VOICE-OVER · own voice, audio only
**Save as:** `voice/recap.wav`  ·  ~27 s spoken

- **`recap_L01`**  Recap. Chips move through four steps: design, fabrication, packaging and devices.
- **`recap_L02`**  TSMC leads foundry, and ASML alone sells EUV machines.
- **`recap_L03`**  Profit sits at the chokepoints, and NVIDIA now out-earns Intel.
- **`recap_L04`**  Policy is a variable: CHIPS subsidies, export controls and India's Semicon 2.0.
- **`recap_L05`**  Talent is a global constraint, and India's strength is in design.
- **`recap_L06`**  And the environmental ledger has two sides: real resource use, and real efficiency gains.

## 29 · take-close · CAMERA · My take (full frame)
**Save as:** `recordings/take-close.mkv`  ·  ~6 s spoken

_Anchor lines (the aligner looks for these; say them your way):_

- **`take-close_L01`**  Before we go, one last thought.
- **`take-close_L02`**  Follow the chokepoints, and you will understand this industry.

_Talking points (prompts only, not a script — improvise between the anchors):_

  - Sum up the one idea you want viewers to remember.
  - Invite viewers to comment: which topic should the next Sector Atlas guide cover?
  - Tease the next video: inside the value chain.

## 30 · outro · VOICE-OVER · own voice, audio only
**Save as:** `voice/outro.wav`  ·  ~11 s spoken

- **`outro_L01`**  Next time, we go inside the value chain: design, EDA, fabrication, equipment and packaging.
- **`outro_L02`**  If this helped, subscribe, and I will see you in the next one.
