#!/usr/bin/env python3
"""
Convert images to AVIF format for web use.

Supports: PNG, JPG, JPEG, WEBP

Examples:
  python avifconverter.py
  python avifconverter.py /path/to/site/images
  python avifconverter.py hero.jpg -o /path/to/site/avif -q 75 -w 400,665,1200
"""

import argparse
import logging
import sys
from pathlib import Path

from imagekit.convert import convert_to_avif
from imagekit.io import RASTER_FORMATS, collect_image_files

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

SUPPORTED_FORMATS = RASTER_FORMATS
DEFAULT_QUALITY = 80


def parse_widths(widths_arg: str | None) -> list[int]:
    if not widths_arg:
        return []
    widths = []
    for part in widths_arg.split(","):
        part = part.strip().lower().removesuffix("w")
        if not part.isdigit() or int(part) <= 0:
            raise ValueError(f"Invalid width '{part}'. Use positive integers like 400,665,1200.")
        widths.append(int(part))
    return sorted(set(widths))


def move_existing_avif_files(source_dir: Path, output_dir: Path) -> int:
    moved = 0
    existing = list(source_dir.glob("*.avif")) + list(source_dir.glob("*.AVIF"))
    for avif_file in existing:
        if avif_file.parent == output_dir:
            continue
        target = output_dir / avif_file.name
        try:
            if target.exists():
                avif_file.unlink()
                logger.info(f"Removed duplicate: {avif_file.name}")
            else:
                avif_file.rename(target)
                logger.info(f"Moved: {avif_file.name} -> {output_dir.name}/{avif_file.name}")
            moved += 1
        except OSError as exc:
            logger.warning(f"Could not move {avif_file.name}: {exc}")
    return moved


def resolve_paths(args: argparse.Namespace) -> tuple[list[Path], Path, bool]:
    script_dir = Path(__file__).parent.absolute()
    default_mode = not args.inputs and not args.input_dir

    if default_mode:
        return [script_dir], script_dir / "avif", True
    if args.input_dir:
        input_dir = Path(args.input_dir).expanduser().resolve()
        output_dir = Path(args.output).expanduser().resolve() if args.output else input_dir / "avif"
        return [input_dir], output_dir, False
    input_paths = [Path(p) for p in args.inputs]
    if args.output:
        output_dir = Path(args.output).expanduser().resolve()
    elif len(input_paths) == 1 and input_paths[0].is_dir():
        output_dir = input_paths[0].expanduser().resolve() / "avif"
    else:
        output_dir = script_dir / "avif"
    return input_paths, output_dir, False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert images to AVIF format for web use.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python avifconverter.py
  python avifconverter.py /path/to/website/images
  python avifconverter.py hero.jpg -o ./avif -q 75 -w 400,665,1200
  python avifconverter.py -i ./photos -o ./site/avif --quality 80 --widths 400,665 --include-full
        """,
    )
    parser.add_argument("inputs", nargs="*", help="Image files or directories to convert")
    parser.add_argument("-i", "--input-dir", help="Input directory")
    parser.add_argument("-o", "--output", help="Output directory (default: avif/ next to the input)")
    parser.add_argument(
        "-q",
        "--quality",
        type=int,
        default=DEFAULT_QUALITY,
        help=f"AVIF quality 0-100 (default: {DEFAULT_QUALITY})",
    )
    parser.add_argument("-w", "--widths", help="Comma-separated widths, e.g. 400,665,1200")
    parser.add_argument("--include-full", action="store_true", help="Also save a full-size AVIF")
    parser.add_argument("--force", action="store_true", help="Overwrite existing AVIF files")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not 0 <= args.quality <= 100:
        logger.error("Quality must be between 0 and 100.")
        return 1
    try:
        widths = parse_widths(args.widths)
    except ValueError as exc:
        logger.error(str(exc))
        return 1

    input_paths, output_dir, default_mode = resolve_paths(args)
    output_dir.mkdir(parents=True, exist_ok=True)

    if default_mode:
        moved = move_existing_avif_files(input_paths[0], output_dir)
        if moved:
            logger.info(f"Moved {moved} existing AVIF file(s) to {output_dir.name}/\n")

    image_files = collect_image_files(input_paths, include_svg=False)
    if not image_files:
        logger.warning("No image files found to convert.")
        return 1

    logger.info(f"Input: {', '.join(str(p) for p in input_paths)}")
    logger.info(f"Output: {output_dir}")
    logger.info(f"Quality: {args.quality}")
    if widths:
        logger.info(f"Widths: {', '.join(str(w) for w in widths)}")
    logger.info(f"Found {len(image_files)} image file(s) to convert.\n")

    converted = failed = skipped = 0
    for img_path in image_files:
        output_path = output_dir / img_path.with_suffix(".avif").name
        c, s, f = convert_to_avif(
            img_path,
            output_path,
            quality=args.quality,
            widths=widths,
            include_full=args.include_full,
            force=args.force,
        )
        converted += c
        skipped += s
        failed += f
        if c:
            logger.info(f"Converted: {img_path.name} ({c} file(s))")
        elif s:
            logger.info(f"Skipped: {img_path.name}")

    logger.info("\n" + "=" * 50)
    logger.info("Conversion Summary:")
    logger.info(f"  Converted: {converted}")
    logger.info(f"  Failed: {failed}")
    logger.info(f"  Skipped: {skipped}")
    logger.info(f"  Source files: {len(image_files)}")
    logger.info(f"  Output: {output_dir}")
    logger.info("=" * 50)
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        logger.info("\nConversion interrupted by user.")
        sys.exit(1)
