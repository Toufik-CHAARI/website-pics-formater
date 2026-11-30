# Project PICTUREs

Toolkit for preparing website photos, logos, and favicons. Uses Python 3, Pillow, and a local Streamlit app.

## Setup

```bash
source env/bin/activate
pip install -r requirements.txt
```

SVG logos need Cairo on the machine:

```bash
brew install cairo
```

## Streamlit app (recommended)

Analyze an image, get format/size recommendations, then export ZIP packs for client sites.

```bash
source env/bin/activate
streamlit run app.py
```

Tabs:

| Tab | What it does |
|-----|----------------|
| **Optimize** | Detect dimensions, suggest quality/widths, export AVIF + WebP (+ JPEG) |
| **Logos** | Transparent PNG/WebP sizes for headers and UI |
| **Favicons** | `favicon.ico`, PNG sizes, apple-touch, android chrome, webmanifest + HTML |
| **Social** | 1200×630 Open Graph card + meta tags |
| **Batch** | Point at a local folder, apply a preset, write files or download a ZIP |

Recommendations are based on file size, pixel dimensions, and whether the image has transparency (logos stay PNG/WebP; photos become AVIF/WebP).

## CLI scripts

The command-line tools still work. They use the same `imagekit` library as the app.

### AVIF Converter (`avifconverter.py`)

Converts PNG, JPG, JPEG, and WEBP images to AVIF format for web use.

**Defaults:** quality `80`, output to `avif/` next to the input.

```bash
python avifconverter.py
python avifconverter.py /path/to/website/images
python avifconverter.py hero.jpg -o ./site/avif -q 75 -w 400,665,1200 --include-full
python avifconverter.py -i ./photos -o ./site/avif --quality 80 --widths 400,665,1200
```

| Flag | Description |
|------|-------------|
| `-q`, `--quality` | Compression quality 0–100 (default: `80`) |
| `-w`, `--widths` | Responsive widths, e.g. `400,665,1200` |
| `--include-full` | Also save full-size AVIF when using `--widths` |
| `-o`, `--output` | Output directory |
| `-i`, `--input-dir` | Input directory |
| `--force` | Overwrite existing AVIF files |

Widths only downscale (never upscale).

### Favicon Converter (`faviconconverter.py`)

Converts a logo (PNG, JPG, JPEG, WEBP, **SVG**) into a favicon set.

```bash
python faviconconverter.py path/to/logo.png
python faviconconverter.py logo.svg -o ./my-site/public --name "My Site"
```

Output: `favicon.ico`, `favicon-16x16.png`, `favicon-32x32.png`, `apple-touch-icon.png`, `android-chrome-192x192.png`, `android-chrome-512x512.png`, `site.webmanifest`.

```html
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
```
