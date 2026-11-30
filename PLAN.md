# Streamlit Agency Image Toolkit

Turn the existing CLI converters into a local Streamlit toolkit for a web agency: analyze each upload, recommend compression/format/sizes, then generate photo variants, logo packs, favicons, OG images, and HTML snippets — including SVG logo support.

## Todos

- [x] Extract shared `imagekit` library from `avifconverter.py` and `faviconconverter.py`; keep CLI wrappers
- [x] Add image analysis + recommendation engine (size, alpha, photo vs logo, format/width/quality presets)
- [x] Implement photo convert (AVIF/WebP/JPEG), logo pack, OG 1200x630, HTML snippets
- [x] Add CairoSVG rasterization with a graceful missing-cairo error in the UI
- [x] Build Streamlit `app.py` with Optimize, Logos, Favicons, Social, and Batch tabs plus ZIP download
- [x] Update `requirements.txt` and README for Streamlit, CairoSVG, and agency workflow

## Architecture

Extract reusable logic from `avifconverter.py` and `faviconconverter.py` into a small package:

- `imagekit/analysis.py` — inspect file, recommend options
- `imagekit/convert.py` — photo encode (AVIF / WebP / JPEG / PNG)
- `imagekit/favicon.py` — existing favicon pack
- `imagekit/logo.py` — website logo PNG/WebP sizes
- `imagekit/social.py` — Open Graph / social crops
- `imagekit/svg.py` — SVG rasterize via CairoSVG
- `imagekit/snippets.py` — HTML `<picture>` / favicon / OG tags
- `app.py` — Streamlit UI (tabs, not a multi-page maze)

CLI files stay: `python avifconverter.py ...` and `python faviconconverter.py ...` import from `imagekit`.

## Core: detect size and offer options

On upload (or folder scan), show:

- Dimensions, file size, format, color mode, transparency, approximate megapixels
- Classification: **photo**, **logo/graphic**, or **too large for web**
- Recommended presets the user can accept or override

Suggested recommendation rules:

| Detection | Recommendation |
|-----------|----------------|
| Photo, width > 1200 | AVIF + WebP at 400 / 665 / 1200, quality 75 |
| Photo, already small | Same formats, skip widths larger than source |
| PNG photo, no alpha | Convert away from PNG |
| Has transparency (logo) | PNG + WebP, keep alpha; do not flatten to AVIF |
| File > ~200 KB for a web photo | Flag as oversized; suggest quality 70–80 and resize |
| Square-ish logo | Favicon pack + logo sizes |
| SVG | Rasterize at 2x needed sizes, keep SVG as source |

UI: checkboxes for formats, preset buttons (Hero, Content, Card, Logo, Favicon, Open Graph), quality slider, width chips. Preview original vs encoded (size in KB + % saved) before download.

## Tools in this version

1. **Optimize photos** — AVIF + WebP (+ optional JPEG fallback). Responsive widths `400, 665, 1200`. Never upscale. Strip EXIF.
2. **Logo pack** — From PNG/JPEG/WebP/SVG: 64, 128, 256, 512, plus header widths 200 / 400. Keep transparency. Output PNG + WebP.
3. **Favicon pack** — Current set plus copy-paste `<head>` snippet. App name field for the manifest.
4. **Open Graph / social** — Canvas 1200×630, contain on brand-color or white. Export JPG + WebP. Generate OG meta tags.
5. **Batch folder** — Local path input. Scan files, apply one preset, write folder or ZIP.
6. **HTML snippets** — `<picture>` / favicon / OG markup ready to copy.

## SVG support

Pillow cannot rasterize SVG. Add **CairoSVG**.

- macOS: `brew install cairo` then `pip install cairosvg`
- `imagekit/svg.py` converts SVG → RGBA PNG in memory, then the same pipelines run
- If Cairo is missing, the UI shows a clear install message instead of crashing

## Streamlit UX

Tabs: **Optimize** | **Logos** | **Favicons** | **Social** | **Batch**

Shared layout: upload / path, analysis + recommendations, preview + generate + download ZIP.

Local-only (agency workstation). No auth, no cloud upload.

## Dependencies

- `streamlit`
- `cairosvg`
- keep `pillow`

```bash
source env/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

CLI usage stays documented.

## Out of scope for this pass

- Cloud hosting / multi-user
- Background removal / AI upscale
- CMS or S3 upload
- Video
