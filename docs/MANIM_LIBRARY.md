# Subject Manim library

73 parameterised templates for Manim Community 0.22, working with the Cairo renderer and, where the scene uses standard mobjects, the OpenGL renderer.
Every template takes `params` so you can reuse it with your own numbers, words and language.

## Use

In a lesson (`lesson.yaml`):

```yaml
- id: s03
  type: library
  template: maths.number_line
  params: {title: "Number line", start: 0, end: 20, jumps: [[0, 5], [5, 12]]}
  theme: chalkboard      # optional
  narration: ["Start at zero and jump five."]
```

Standalone with plain Manim (from the repo root):

```powershell
uv run manim -qh examples/manim/maths/maths_examples.py NumberLine
uv run manim --renderer opengl -qh examples/manim/devanagari/devanagari_examples.py Matra
```

Edit the `params = {}` line of the class in `examples/manim/<subject>/<subject>_examples.py` to use your own content.

CLI:

```powershell
uv run evf manim list [--subject maths] [--json]      # templates, descriptions and default params
uv run evf manim preview chemistry.bohr_model --params params.json [--video] [--renderer opengl]
uv run evf manim gallery [--subject physics] [--theme ocean] [--out work/manim-gallery]
```

The gallery writes one preview PNG per template plus `index.html`.

## Themes

`slate`, `chalkboard`, `notebook`, `sunshine`, `ocean`, `berry`. Set `theme:` on a scene, `library_theme:` on the lesson or course, or leave it on `auto`, which picks a theme from the lesson id so neighbouring lessons do not look identical. Each theme has its own background, colours, grid and title style.

Shared helpers in `core.py` (`LessonScene`): step-by-step reveals timed to narration beats (`reveal_steps`, `step_times`), teacher pointer (`point_at`), highlighter (`highlight`), tablet handwriting reveal (`handwriting_reveal`), and mascot overlays (`mascot`). Mascot rule: Mithu the Parrot only for Hindi/Marathi; Bella the Bunny for English. If `mithu` is requested for a non-Hindi/Marathi language it is replaced by Bella.

## Devanagari (Hindi / Marathi)

Devanagari text is drawn with Manim `Text` (Pango shaping), never LaTeX, so conjuncts (क्ष, त्र, ज्ञ), matras, reph and the Marathi ळ render correctly when a proper Devanagari font is installed. The library picks the first installed font from: Noto Sans Devanagari, Noto Serif Devanagari, Mangal, Nirmala UI, Kohinoor Devanagari, Devanagari Sangam MN, Mukta, Hind. Override with `EVF_DEVANAGARI_FONT`.

Install the font:

* **Windows:** Nirmala UI is built in. For Noto Sans Devanagari download it from https://fonts.google.com/noto/specimen/Noto+Sans+Devanagari, unzip, select the .ttf files, right-click > Install for all users.
* **macOS:** download the same zip and open the .ttf files in Font Book > Install.
* **Linux:** `sudo apt install fonts-noto-core` (or `fonts-noto`), then `fc-cache -f`.

Check: `fc-list | grep -i devanagari` (macOS/Linux) and render `uv run evf manim preview devanagari.matra`.

## Templates

### Shared helpers and cards (5)

| Template | What it shows | Default params |
|---|---|---|
| `common.title_card` | Lesson title card with subtitle and a small badge (class / subject). | `{"title": "Fractions", "subtitle": "Class 3 Maths", "badge": ""}` |
| `common.recap_card` | Recap card: key points appear one by one with tick marks (Revise stage). | `{"title": "Let's revise", "points": ["Numerator is on top", "Denominator is at the bottom", "Same denominator: add the numerators"]}` |
| `common.quiz_card` | Quiz card with question, options A-D, a pause prompt and the answer reveal. | `{"title": "Quick quiz", "question": "What is 1/2 + 1/4?", "options": ["2/6", "3/4", "1/4", "2/4"], "answer": 1, "explanation": "1/2 = 2/4, so 2/4 + 1/4 = 3/4."}` |
| `common.handwriting` | Handwriting / tablet reveal: lines appear as if written by a pen. | `{"title": "", "lines": ["Area = length × breadth", "A = l × b"], "hand_font": ""}` |
| `common.pointer_demo` | Teacher pointer + highlighter over a list of labelled items. | `{"title": "Look here", "items": ["Numerator", "Vinculum (bar)", "Denominator"], "highlight": [1]}` |

### Maths (17)

| Template | What it shows | Default params |
|---|---|---|
| `maths.number_line` | Number line with jumps (counting, addition, subtraction, negatives). | `{"title": "Number line", "start": 0, "end": 10, "step": 1, "jumps": [{"from": 0, "to": 3, "label": "+3"}, {"from": 3, "to": 7, "label": "+4"}], "marks": [], ...` |
| `maths.place_value` | Place-value blocks: thousands cubes, hundreds flats, tens rods, ones units. | `{"title": "Place value", "number": 2347, "show_expanded": true}` |
| `maths.fractions_pie` | Fraction as a pie: equal slices, numerator slices shaded, optional comparison. | `{"title": "Fractions", "numerator": 3, "denominator": 4, "compare": null, "caption": ""}` |
| `maths.fractions_bar` | Fraction bars (strips) to compare or add fractions with like denominators. | `{"title": "Fraction bars", "bars": [{"numerator": 1, "denominator": 2, "label": "1/2"}, {"numerator": 1, "denominator": 4, "label": "1/4"}], "result": null}` |
| `maths.addition_carrying` | Column addition with carrying (regrouping), one column per step. | `{"title": "Addition with carrying", "a": 47, "b": 38}` |
| `maths.subtraction_borrowing` | Column subtraction with borrowing (regrouping), one column per step. | `{"title": "Subtraction with borrowing", "a": 62, "b": 27}` |
| `maths.multiplication_table` | Multiplication table of a number, revealed row by row. | `{"title": "Times table", "number": 7, "upto": 10}` |
| `maths.long_division` | Long division laid out step by step (divide, multiply, subtract, bring down). | `{"title": "Long division", "dividend": 972, "divisor": 4}` |
| `maths.algebra_steps` | Solve an equation step by step; each line shows the operation applied. | `{"title": "Solving equations", "steps": [{"eq": "3x + 5 = 20", "op": ""}, {"eq": "3x = 15", "op": "subtract 5 from both sides"}, {"eq": "x = 5", "op": "divid...` |
| `maths.coordinate_graph` | Cartesian plane with plotted points, lines joining them and function plots. | `{"title": "Coordinate geometry", "x_range": [-5, 5], "y_range": [-4, 4], "points": [{"x": 1, "y": 2, "label": "A(1, 2)"}, {"x": -3, "y": -1, "label": "B(−3, ...` |
| `maths.angles` | Angles: draw an angle with its measure, types (acute/right/obtuse), complementary / supplementary pairs. | `{"title": "Angles", "angles": [{"degrees": 45, "label": "acute"}, {"degrees": 90, "label": "right"}, {"degrees": 130, "label": "obtuse"}]}` |
| `maths.triangles` | Triangle with labelled vertices, sides and angles; optional classification note. | `{"title": "Triangles", "vertices": [[-2.5, -1.5], [2.5, -1.5], [0.3, 2.0]], "labels": ["A", "B", "C"], "sides": ["c", "a", "b"], "angles": ["", "", ""], "not...` |
| `maths.circles` | Circle with centre, radius, diameter, chord, tangent and arc labelled step by step. | `{"title": "Circle", "parts": ["radius", "diameter", "chord", "tangent"], "labels": true}` |
| `maths.pythagoras` | Pythagoras theorem: right triangle with squares on each side and area labels. | `{"title": "Pythagoras theorem", "a": 3, "b": 4, "unit": "cm"}` |
| `maths.area` | Mensuration: rectangle / square / triangle / circle / parallelogram with dimensions and area formula. | `{"title": "Area", "shape": "rectangle", "length": 6, "breadth": 4, "unit": "cm", "show_grid": true}` |
| `maths.bar_chart` | Bar chart built bar by bar with values and axis labels. | `{"title": "Favourite fruit", "labels": ["Mango", "Apple", "Banana", "Guava"], "values": [8, 5, 6, 3], "x_label": "Fruit", "y_label": "Children", "horizontal"...` |
| `maths.pie_chart` | Pie chart drawn slice by slice with legend and percentages. | `{"title": "Pie chart", "labels": ["Study", "Play", "Sleep", "Other"], "values": [6, 3, 9, 6]}` |

### Science (primary / middle) (8)

| Template | What it shows | Default params |
|---|---|---|
| `science.plant_parts` | Labelled plant: roots, stem, leaf, flower, fruit, bud (labels appear one by one). | `{"title": "Parts of a plant", "labels": {"flower": "Flower", "fruit": "Fruit", "leaf": "Leaf", "bud": "Bud", "stem": "Stem", "roots": "Roots"}}` |
| `science.body_systems` | Human body outline with a chosen system highlighted and labelled (digestive, respiratory, circulatory). | `{"title": "Digestive system", "system": "digestive"}` |
| `science.life_cycle` | Life cycle as a circular diagram with arrows (butterfly, frog, plant...). | `{"title": "Life cycle of a butterfly", "stages": ["Egg", "Caterpillar (larva)", "Pupa (chrysalis)", "Butterfly"], "colors": []}` |
| `science.water_cycle` | Water cycle: sun, sea, evaporation, condensation (cloud), precipitation, collection. | `{"title": "The water cycle", "labels": {"evaporation": "Evaporation", "condensation": "Condensation", "precipitation": "Precipitation", "collection": "Collec...` |
| `science.states_of_matter` | Solid, liquid and gas as particle arrangements in containers, with changes of state. | `{"title": "States of matter", "states": ["solid", "liquid", "gas"], "show_changes": true}` |
| `science.food_chain` | Food chain with arrows showing energy flow (producer -> consumers) and role labels. | `{"title": "Food chain", "chain": ["Grass", "Grasshopper", "Frog", "Snake", "Eagle"], "roles": ["Producer", "Primary consumer", "Secondary consumer", "Tertiar...` |
| `science.solar_system` | Sun and planets on orbits (sizes not to scale), labels, optional rotation. | `{"title": "The solar system", "planets": [["Mercury", "#B0BEC5", 0.08], ["Venus", "#FFCC80", 0.13], ["Earth", "#42A5F5", 0.14], ["Mars", "#EF5350", 0.11], ["...` |
| `science.day_and_night` | Day and night: the Sun lights one half of the Earth while it spins on its tilted axis. | `{"title": "Day and night", "spin": true, "labels": true}` |

### Physics (10)

| Template | What it shows | Default params |
|---|---|---|
| `physics.distance_time` | Distance-time graph: one or more series (points or expression); slope = speed. | `{"title": "Distance-time graph", "x_range": [0, 10, 2], "y_range": [0, 50, 10], "series": [{"points": [[0, 0], [2, 10], [4, 20], [6, 20], [8, 35], [10, 50]],...` |
| `physics.velocity_time` | Velocity-time graph: slope = acceleration, area under graph = displacement. | `{"title": "Velocity-time graph", "x_range": [0, 10, 2], "y_range": [0, 20, 5], "series": [{"points": [[0, 0], [4, 12], [7, 12], [10, 0]], "label": "car"}], "...` |
| `physics.free_body` | Free-body diagram: object with force arrows (weight, normal, friction, applied, tension). | `{"title": "Free-body diagram", "object": "block", "surface": "incline", "angle": 25, "forces": [{"name": "N", "dir": "normal", "len": 1.6}, {"name": "mg", "d...` |
| `physics.circuit` | Simple circuit with standard symbols: cell/battery, switch, bulb/resistor, ammeter, voltmeter. | `{"title": "Simple circuit", "components": ["battery", "switch", "bulb", "resistor"], "closed": true, "show_current": true}` |
| `physics.reflection` | Reflection of light: plane mirror, normal, incident and reflected rays, i = r. | `{"title": "Reflection of light", "angle": 40, "mirror_label": "Plane mirror"}` |
| `physics.refraction` | Refraction at a plane boundary (air -> glass/water): normal, angles of incidence and refraction. | `{"title": "Refraction of light", "angle_i": 45, "angle_r": 28, "medium": "Glass"}` |
| `physics.lens` | Ray diagram for a convex or concave lens: object, F, 2F and image formed by principal rays. | `{"title": "Convex lens", "kind": "convex", "object_at": 2.6, "focal": 1.6}` |
| `physics.waves` | Transverse wave with wavelength, amplitude, crest and trough labels; optional travelling motion. | `{"title": "Waves", "wavelengths": 2.5, "amplitude": 1.2, "labels": true, "travel": true, "longitudinal": false}` |
| `physics.magnetism` | Bar magnet with field lines from N to S and a compass needle. | `{"title": "Magnetic field lines", "lines": 3, "compass": true}` |
| `physics.lever` | Simple machines: lever (classes 1-3) with fulcrum, load and effort; moment balance. | `{"title": "Levers", "lever_class": 1, "load": 60, "load_arm": 1.0, "effort_arm": 3.0, "unit": "N"}` |

### Chemistry (7)

| Template | What it shows | Default params |
|---|---|---|
| `chemistry.bohr_model` | Bohr model of an atom: nucleus (protons/neutrons) and electrons in shells, filled shell by shell. | `{"title": "Atomic structure", "symbol": "Na", "protons": 11, "neutrons": 12, "shells": []}` |
| `chemistry.electron_configuration` | Electron configuration written shell by shell (K, L, M) with orbital boxes for 1s 2s 2p. | `{"title": "Electron configuration", "symbols": ["C", "O", "Na"]}` |
| `chemistry.periodic_table` | Periodic-table snippet (first 20 elements or a chosen set) with groups/periods highlighted. | `{"title": "Periodic table", "highlight": ["Na", "K"], "highlight_group": null, "highlight_period": null}` |
| `chemistry.equation_balancing` | Balance a chemical equation step by step, showing atom counts on both sides. | `{"title": "Balancing equations", "reactants": ["H2", "O2"], "products": ["H2O"], "steps": [{"coefs": [1, 1, 1], "note": "Count atoms: H 2 = 2, O 2 ≠ 1"}, {"c...` |
| `chemistry.molecule` | Molecule / bond diagram: atoms as coloured circles with single, double or triple bonds. | `{"title": "Water molecule", "atoms": [{"el": "O", "x": 0, "y": 0}, {"el": "H", "x": -1.2, "y": -0.9}, {"el": "H", "x": 1.2, "y": -0.9}], "bonds": [[0, 1, 1],...` |
| `chemistry.ph_scale` | pH scale 0-14 coloured from acid to base with example substances. | `{"title": "Acids, bases and the pH scale", "examples": {"1": "Stomach acid", "3": "Vinegar", "5": "Coffee", "7": "Pure water", "9": "Baking soda", "11": "Soa...` |
| `chemistry.particle_motion` | Particles in solid / liquid / gas with motion (vibrate, slide, fly). | `{"title": "Particle motion", "state": "liquid", "seconds_motion": 3.0}` |

### Biology (6)

| Template | What it shows | Default params |
|---|---|---|
| `biology.plant_cell` | Labelled plant cell: cell wall, cell membrane, cytoplasm, nucleus, vacuole, chloroplasts. | `{"title": "Plant cell", "labels": true}` |
| `biology.animal_cell` | Labelled animal cell: cell membrane, cytoplasm, nucleus, mitochondria. | `{"title": "Animal cell", "labels": true}` |
| `biology.organ` | Labelled organ diagram (heart, lungs, brain, kidney) drawn with simple shapes. | `{"title": "Human heart", "organ": "heart"}` |
| `biology.process_flow` | Process flow with arrows: photosynthesis, digestion or any sequence of steps. | `{"title": "Photosynthesis", "steps": ["Sunlight + chlorophyll", "Water from roots", "Carbon dioxide from air", "Glucose + oxygen"], "equation": "6CO2 + 6H2O ...` |
| `biology.photosynthesis` | Photosynthesis: leaf takes in CO2 and water, uses sunlight, gives out oxygen and makes glucose. | `{"title": "Photosynthesis"}` |
| `biology.digestion` | Digestion as a flow through the alimentary canal. | `{"title": "Digestion", "steps": ["Mouth", "Food pipe", "Stomach", "Small intestine", "Large intestine"]}` |

### English (7)

| Template | What it shows | Default params |
|---|---|---|
| `english.phonics_reveal` | Letter-sound reveal: each letter (or digraph) pops in with its sound. | `{"title": "Letter sounds", "items": [{"letters": "s", "sound": "/s/", "word": "sun"}, {"letters": "a", "sound": "/a/", "word": "ant"}, {"letters": "sh", "sou...` |
| `english.blending` | Blending: sounds shown apart, then slide together to make the word. | `{"title": "Blend the sounds", "sounds": ["c", "a", "t"], "word": "cat", "picture_word": ""}` |
| `english.word_building` | Word building: a word family built by changing the onset (c/h/m + at). | `{"title": "Word building", "rime": "at", "onsets": ["c", "h", "m", "b", "r"]}` |
| `english.parts_of_speech` | Parts of speech: words of a sentence highlighted and labelled by type. | `{"title": "Parts of speech", "words": [["The", "article"], ["little", "adjective"], ["cat", "noun"], ["sat", "verb"], ["quietly", "adverb"]]}` |
| `english.tense_change` | Grammar transformation: tense change shown as before -> after with the changed verb highlighted. | `{"title": "Tense change", "pairs": [{"from": "She walks to school.", "to": "She walked to school.", "label": "present → past"}, {"from": "They play cricket."...` |
| `english.vocabulary_card` | Vocabulary cards: word, meaning, example sentence (and optional synonym). | `{"title": "New words", "cards": [{"word": "brave", "meaning": "ready to face danger", "example": "The brave girl saved the puppy.", "synonym": "courageous"},...` |
| `english.reading_karaoke` | Reading passage with karaoke-style word highlighting, one word at a time. | `{"title": "Let's read", "text": "The sun is up. The birds sing in the trees. We walk to school together.", "words_per_line": 6}` |

### Hindi and Marathi (Devanagari) (6)

| Template | What it shows | Default params |
|---|---|---|
| `devanagari.varnamala` | Varnamala grid: swar and vyanjan (varga rows), revealed row by row. | `{"title": "वर्णमाला", "section": "all", "language": "hi"}` |
| `devanagari.matra` | Matra attachment: consonant + vowel sign join to form a syllable, one matra per step. | `{"title": "काना आणि मात्रा", "consonant": "क", "matras": ["ा", "ि", "ी", "ु", "ू", "े", "ै", "ो", "ौ"], "language": "mr"}` |
| `devanagari.barakhadi` | Barakhadi table: consonants x vowel signs (क का कि की ...), row by row. | `{"title": "बाराखडी", "consonants": ["क", "ख", "ग", "घ"], "language": "mr", "highlight_column": null}` |
| `devanagari.word_formation` | Word formation: letters/syllables fly in and join into a word, with meaning. | `{"title": "शब्द तयार करूया", "parts": ["कि", "ता", "ब"], "word": "किताब", "meaning": "book", "language": "hi"}` |
| `devanagari.stroke_reveal` | Handwriting / stroke-order reveal: letters or words written left to right with a pen. | `{"title": "", "lines": ["कमल", "नमस्कार"], "language": "hi"}` |
| `devanagari.karaoke` | Kahani / rhyme lines with karaoke highlighting by akshara (syllable) or word. | `{"title": "", "lines": ["चांदोमामा ये ना", "माझ्या दारी ये ना"], "unit": "word", "language": "mr"}` |

### History, geography, economics, computer science (7)

| Template | What it shows | Default params |
|---|---|---|
| `social.timeline` | History timeline with dated events placed above and below the line. | `{"title": "Timeline", "events": [{"year": "1857", "text": "Revolt of 1857"}, {"year": "1885", "text": "Indian National Congress founded"}, {"year": "1930", "...` |
| `social.compass` | Compass rose with cardinal and ordinal directions, revealed step by step. | `{"title": "Directions", "ordinal": true, "language_labels": null}` |
| `social.latitude_longitude` | Globe grid: Equator, Tropics, poles, latitudes and longitudes, Prime Meridian. | `{"title": "Latitudes and longitudes", "highlight": "equator"}` |
| `social.supply_demand` | Supply and demand curves with equilibrium; optional demand/supply shift. | `{"title": "Supply and demand", "shift": null}` |
| `social.flowchart` | Flowchart with start/end (oval), process (rectangle), decision (diamond) and arrows. | `{"title": "Flowchart", "nodes": [{"id": "a", "text": "Start", "kind": "start"}, {"id": "b", "text": "Read number n", "kind": "process"}, {"id": "c", "text": ...` |
| `social.binary` | Binary numbers: place values 128..1 and conversion of a decimal number to binary, bit by bit. | `{"title": "Binary numbers", "number": 77, "bits": 8}` |
| `social.sorting` | Bubble sort animated: compare neighbours, swap if out of order. | `{"title": "Bubble sort", "array": [5, 2, 8, 1, 4]}` |

## Files

* `edu_video_forge/manim_lib/core.py`: base scene, registry, fonts, helpers, mascots
* `edu_video_forge/manim_lib/themes.py`: themes
* `edu_video_forge/manim_lib/<subject>.py`: templates
* `edu_video_forge/manim_lib/render.py`: renders one template from a JSON spec
* `edu_video_forge/manim_lib/gallery.py`: gallery
* `examples/manim/<subject>/`: standalone scenes for plain `manim`
