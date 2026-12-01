# The_Practical_Guide — colour palette and type

Use this system in the edu-mac-forge video pipeline (titles, lower thirds, end cards, thumbnails and slide scenes) so YouTube, X and course videos stay consistent.

## Colours

| Token | Hex | RGB | Use |
|---|---|---|---|
| Ink Deep | `#040B1B` | 4, 11, 27 | Logo fill, avatar background, deepest video backdrop |
| Ink | `#070C18` | 7, 12, 24 | Primary background, banners, title cards |
| Surface | `#0E1524` | 14, 21, 36 | Raised panels, code-window chrome, cards |
| Elevated | `#161E32` | 22, 30, 50 | Hover / secondary panels |
| Line | `#243044` | 36, 48, 68 | Hairline rules, grid, dividers |
| Muted | `#8A94A7` | 138, 148, 167 | Captions, metadata, disabled text |
| Soft | `#C4CCDA` | 196, 204, 218 | Taglines, secondary body text on dark |
| Text | `#F3F6FB` | 243, 246, 251 | Primary type, wordmark, "PG" monogram |
| Teal | `#2EE8D0` | 46, 232, 208 | **Sole accent.** Rings, rules, highlights, CTAs, progress, key terms |
| Teal Bright | `#5FF0DC` | 95, 240, 220 | Soft inner highlights, hover glow |
| Teal Deep | `#10A898` | 16, 168, 152 | Pressed / darker teal states |

Do not introduce a second accent (no pink, gold or purple). The previous BuildWithWaqar pink-on-purple palette is retired.

## Type

| Role | Family | Weight | Notes |
|---|---|---|---|
| Monogram ("PG") | Geist | ExtraBold (800) | Logo and watermark only |
| Wordmark / display | Geist | Bold (700) | "The Practical Guide", video titles, end-card name |
| Body / tagline | Inter | Medium (500), optical size 14–18 | Taglines, descriptions, lower-third body |
| Code / handles | Geist Mono | Regular / Medium (400–500) | Code, `@` handles, terminal scenes |

Geist (sans), Inter (sans) and Geist Mono are the brand typefaces. If a scene already uses a coding font in-editor (IntelliJ, terminal), leave the editor font alone and use Geist / Inter only for on-screen titles and labels.

## Logo construction (for motion / 3D reuse)

- Circular badge on Ink Deep.
- Teal ring with a soft teal glow, plus a thin inner highlight (gives a faint double-ring, compass-bezel feel).
- Small teal north-pointing triangle just inside the top of the ring.
- "PG" in Geist ExtraBold, off-white `#F3F6FB`, optically centred a touch below geometric centre so it balances the north tick.
- The square `logo.png` is full-bleed ink (YouTube and X crop avatars to a circle). `youtube-watermark.png` is the same badge on a transparent field.

## Layout notes

- YouTube banner: 2560×1440; keep all type and the mark inside the centred 1546×423 safe area.
- X header: 1500×500; keep type and the mark to the right of x ≈ 280 so the profile photo does not cover them.
- Wordmark lockup: "The Practical Guide" over a full-width teal rule, tagline underneath in Soft.
