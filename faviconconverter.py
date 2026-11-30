#!/usr/bin/env python3
"""
Convert an image or logo to favicon files for web use.

Supports: PNG, JPG, JPEG, WEBP, SVG
"""

import argparse
import logging
import sys
from pathlib import Path

from imagekit.favicon import convert_to_favicon, find_input_image
from imagekit.io import SUPPORTED_FORMATS

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert an image or logo into favicon files for web use."
    )
    parser.add_argument(
        "input",
        nargs="?",
        help="Source image path (PNG, JPG, JPEG, WEBP, SVG). "
        "If omitted, looks for logo.* or the first image in the script directory.",
    )
    parser.add_argument(
        "-o",
        "--output",
        help="Output directory (default: ./favicon next to this script)",
    )
    parser.add_argument(
        "--name",
        default="App",
        help="App/site name used in site.webmanifest (default: App)",
    )
    return parser.parse_args()


def main() -> int:
    script_dir = Path(__file__).parent.absolute()
    args = parse_args()

    input_path = Path(args.input) if args.input else None
    source = find_input_image(script_dir, input_path)
    if source is None:
        logger.error(
            "No source image found. Pass a file path or place logo.png in the script directory. "
            f"Supported: {', '.join(sorted(SUPPORTED_FORMATS))}"
        )
        return 1

    output_dir = Path(args.output).expanduser().resolve() if args.output else script_dir / "favicon"
    logger.info(f"Source image: {source}")
    logger.info(f"Output directory: {output_dir}")

    if convert_to_favicon(source, output_dir, args.name):
        logger.info("Favicon conversion completed successfully.")
        return 0
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        logger.info("Conversion interrupted by user.")
        sys.exit(1)
