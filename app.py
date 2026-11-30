#!/usr/bin/env python3
"""Local Streamlit toolkit for website images and logos."""

from __future__ import annotations

import subprocess
import sys
from io import BytesIO
from pathlib import Path

import streamlit as st
from PIL import Image

from imagekit.analysis import PRESETS, ImageReport, analyze_image, analyze_path
from imagekit.convert import encode_photo_variants, write_encoded_files
from imagekit.favicon import favicon_files_from_image
from imagekit.io import collect_image_files, load_image
from imagekit.logo import logo_pack_from_image
from imagekit.snippets import favicon_snippet, format_bytes, og_snippet, picture_snippet
from imagekit.social import social_card_from_image
from imagekit.svg import cairo_available, cairo_error_message
from imagekit.types import EncodedFile
from imagekit.ziputil import zip_files

st.set_page_config(page_title="Agency Image Kit", layout="wide")

UPLOAD_TYPES = ["png", "jpg", "jpeg", "webp", "svg"]
PHOTO_FORMATS = ["AVIF", "WEBP", "JPEG"]
LOGO_FORMATS = ["PNG", "WEBP"]


def _load_upload(uploaded) -> tuple[Image.Image, ImageReport] | None:
    data = uploaded.getvalue()
    suffix = Path(uploaded.name).suffix.lower()
    if suffix == ".svg" and not cairo_available():
        st.error(cairo_error_message())
        return None
    try:
        image = load_image(data, uploaded.name)
    except Exception as exc:
        st.error(f"Could not open {uploaded.name}: {exc}")
        return None
    report = analyze_image(image, uploaded.name, len(data))
    return image, report


def _show_report(report: ImageReport) -> None:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Size", report.file_size_label)
    c2.metric("Dimensions", f"{report.width} × {report.height}")
    c3.metric("Type", report.kind)
    c4.metric("Preset", PRESETS.get(report.recommended_preset, {}).get("label", report.recommended_preset))
    st.caption(
        f"{report.format} · {report.mode} · {report.aspect_ratio} · "
        f"{report.megapixels} MP · alpha={'yes' if report.has_alpha else 'no'}"
    )
    for warning in report.warnings:
        st.warning(warning)
    for note in report.notes:
        st.info(note)
    st.write(
        f"**Suggested formats:** {', '.join(report.recommended_formats)} · "
        f"**quality {report.recommended_quality}** · "
        f"**widths:** {', '.join(str(w) for w in report.recommended_widths) or 'full size'}"
    )


def _file_table(files: list[EncodedFile]) -> None:
    st.dataframe(
        [
            {
                "file": item.name,
                "format": item.format,
                "pixels": f"{item.width}×{item.height}" if item.width else "—",
                "size": format_bytes(item.size),
            }
            for item in files
        ],
        hide_index=True,
        use_container_width=True,
    )
    original = st.session_state.get("_original_size")
    if original:
        total = sum(item.size for item in files)
        st.caption(f"Output total {format_bytes(total)} (source was {format_bytes(original)})")


def _download_zip(files: list[EncodedFile], name: str) -> None:
    st.download_button(
        "Download ZIP",
        data=zip_files(files),
        file_name=name,
        mime="application/zip",
        type="primary",
    )


def _preview(image: Image.Image) -> None:
    preview = image.copy()
    preview.thumbnail((720, 720))
    st.image(preview, caption="Source preview")


def _stem(name: str) -> str:
    return Path(name).stem


def _normalize_path(raw: str) -> str:
    return raw.strip().strip('"').strip("'")


def _clipboard_text() -> str:
    try:
        if sys.platform == "darwin":
            result = subprocess.run(["pbpaste"], capture_output=True, text=True, check=False)
        elif sys.platform.startswith("linux"):
            result = subprocess.run(
                ["xclip", "-selection", "clipboard", "-o"],
                capture_output=True,
                text=True,
                check=False,
            )
        elif sys.platform == "win32":
            result = subprocess.run(
                ["powershell", "-NoProfile", "-Command", "Get-Clipboard"],
                capture_output=True,
                text=True,
                check=False,
            )
        else:
            return ""
    except FileNotFoundError:
        return ""
    if result.returncode != 0:
        return ""
    return result.stdout or ""


def _pick_folder() -> str:
    if sys.platform == "darwin":
        script = 'POSIX path of (choose folder with prompt "Select image folder")'
        result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, check=False)
        if result.returncode == 0:
            return result.stdout.strip()
    return ""


def _folder_path_field(label: str, session_key: str, placeholder: str) -> str:
    with st.container(horizontal=True):
        if st.button("Paste path", key=f"{session_key}_paste", help="Paste a folder path from the clipboard"):
            pasted = _normalize_path(_clipboard_text())
            if pasted:
                st.session_state[session_key] = pasted
            else:
                st.warning("Clipboard is empty or could not be read.")
        if sys.platform == "darwin" and st.button(
            "Choose folder",
            key=f"{session_key}_browse",
            help="Open a folder picker",
        ):
            picked = _pick_folder()
            if picked:
                st.session_state[session_key] = picked
    return st.text_input(label, key=session_key, placeholder=placeholder)


def page_optimize() -> None:
    st.subheader("Optimize photos")
    uploaded = st.file_uploader("Photo", type=UPLOAD_TYPES, key="opt_file")
    if not uploaded:
        st.caption("Upload a photo. The kit detects dimensions and suggests web sizes.")
        return

    loaded = _load_upload(uploaded)
    if not loaded:
        return
    image, report = loaded
    if st.session_state.get("opt_name") != uploaded.name:
        st.session_state.pop("opt_files", None)
        st.session_state["opt_name"] = uploaded.name
    st.session_state["_original_size"] = report.file_size
    col_a, col_b = st.columns([1, 1.2])
    with col_a:
        _preview(image)
        _show_report(report)
        if report.kind == "logo":
            st.warning("This looks like a logo. Prefer the Logos or Favicons tab to keep transparency.")

    with col_b:
        preset_key = st.selectbox(
            "Preset",
            ["hero", "content", "card"],
            index=["hero", "content", "card"].index(report.recommended_preset)
            if report.recommended_preset in {"hero", "content", "card"}
            else 0,
            format_func=lambda k: PRESETS[k]["label"],
        )
        preset = PRESETS[preset_key]
        formats = st.multiselect("Formats", ["AVIF", "WEBP", "JPEG"], default=preset["formats"])
        quality = st.slider("Quality", 40, 100, report.recommended_quality)
        default_widths = report.recommended_widths or preset["widths"]
        widths = st.multiselect(
            "Max widths (never upscaled)",
            [400, 665, 800, 1200, 1600, 1920],
            default=[w for w in default_widths if w in {400, 665, 800, 1200, 1600, 1920}] or [400],
        )
        include_full = st.checkbox("Also keep full-size encode", value=not widths)
        if st.button("Generate", type="primary", disabled=not formats):
            files = encode_photo_variants(
                image,
                _stem(uploaded.name),
                formats=formats,
                widths=widths,
                quality=quality,
                include_full=include_full,
            )
            st.session_state["opt_files"] = files

        files = st.session_state.get("opt_files")
        if files:
            _file_table(files)
            _download_zip(files, f"{_stem(uploaded.name)}-web.zip")
            st.code(picture_snippet(files, alt=_stem(uploaded.name).replace("-", " ")), language="html")


def page_logos() -> None:
    st.subheader("Logo pack")
    uploaded = st.file_uploader("Logo", type=UPLOAD_TYPES, key="logo_file")
    if not uploaded:
        return
    loaded = _load_upload(uploaded)
    if not loaded:
        return
    image, report = loaded
    if st.session_state.get("logo_name") != uploaded.name:
        st.session_state.pop("logo_files", None)
        st.session_state["logo_name"] = uploaded.name
    st.session_state["_original_size"] = report.file_size
    col_a, col_b = st.columns([1, 1.2])
    with col_a:
        _preview(image)
        _show_report(report)
    with col_b:
        formats = st.multiselect("Formats", ["PNG", "WEBP"], default=["PNG", "WEBP"])
        quality = st.slider("WebP quality", 50, 100, 80, key="logo_q")
        if st.button("Generate logo pack", type="primary"):
            st.session_state["logo_files"] = logo_pack_from_image(
                image, _stem(uploaded.name), formats=formats, quality=quality
            )
        files = st.session_state.get("logo_files")
        if files:
            _file_table(files)
            _download_zip(files, f"{_stem(uploaded.name)}-logo-pack.zip")


def page_favicons() -> None:
    st.subheader("Favicon pack")
    uploaded = st.file_uploader("Logo or mark", type=UPLOAD_TYPES, key="fav_file")
    if not uploaded:
        return
    loaded = _load_upload(uploaded)
    if not loaded:
        return
    image, report = loaded
    if st.session_state.get("fav_name") != uploaded.name:
        st.session_state.pop("fav_files", None)
        st.session_state["fav_name"] = uploaded.name
    st.session_state["_original_size"] = report.file_size
    col_a, col_b = st.columns([1, 1.2])
    with col_a:
        _preview(image)
        _show_report(report)
    with col_b:
        app_name = st.text_input("Site name (manifest)", value="My Site")
        if st.button("Generate favicons", type="primary"):
            st.session_state["fav_files"] = favicon_files_from_image(image, app_name)
        files = st.session_state.get("fav_files")
        if files:
            _file_table(files)
            _download_zip(files, "favicon-pack.zip")
            st.code(favicon_snippet(), language="html")


def page_social() -> None:
    st.subheader("Open Graph / social")
    uploaded = st.file_uploader("Image", type=UPLOAD_TYPES, key="og_file")
    if not uploaded:
        return
    loaded = _load_upload(uploaded)
    if not loaded:
        return
    image, report = loaded
    if st.session_state.get("og_name") != uploaded.name:
        st.session_state.pop("og_files", None)
        st.session_state["og_name"] = uploaded.name
    st.session_state["_original_size"] = report.file_size
    col_a, col_b = st.columns([1, 1.2])
    with col_a:
        _preview(image)
        _show_report(report)
    with col_b:
        background = st.color_picker("Background", "#ffffff")
        quality = st.slider("Quality", 50, 100, 80, key="og_q")
        title = st.text_input("OG title (optional)")
        if st.button("Generate 1200×630", type="primary"):
            files = social_card_from_image(
                image, _stem(uploaded.name), background=background, quality=quality
            )
            st.session_state["og_files"] = files
            preview = Image.open(BytesIO(files[0].data))
            st.image(preview, caption="1200 × 630 preview")
        files = st.session_state.get("og_files")
        if files:
            _file_table(files)
            _download_zip(files, f"{_stem(uploaded.name)}-og.zip")
            jpg = next((f for f in files if f.format == "JPEG"), files[0])
            st.code(og_snippet(jpg.name, title=title), language="html")


def page_batch() -> None:
    st.subheader("Batch folder")
    st.caption(
        "Copy a folder path in Finder (right-click → Copy … as Pathname), then click **Paste path**. "
        "On macOS you can also use **Choose folder**."
    )
    folder = _folder_path_field(
        "Folder path",
        session_key="batch_folder",
        placeholder="/path/to/client/images",
    )
    output = _folder_path_field(
        "Output folder (optional)",
        session_key="batch_output",
        placeholder="Leave empty to download a ZIP",
    )
    mode = st.selectbox(
        "Apply",
        ["auto", "hero", "content", "card", "logo"],
        format_func=lambda k: {
            "auto": "Auto (logo pack if transparent/SVG, otherwise photo)",
            "hero": "Photos — hero widths",
            "content": "Photos — content widths",
            "card": "Photos — card width",
            "logo": "Logo pack for every file",
        }[k],
    )
    if mode == "logo":
        logo_formats = st.multiselect(
            "Output formats",
            LOGO_FORMATS,
            default=PRESETS["logo"]["formats"],
            key="batch_logo_formats",
        )
        photo_formats: list[str] = []
    elif mode == "auto":
        photo_formats = st.multiselect(
            "Photo formats",
            PHOTO_FORMATS,
            default=PRESETS["hero"]["formats"],
            key="batch_photo_formats",
        )
        logo_formats = st.multiselect(
            "Logo formats",
            LOGO_FORMATS,
            default=PRESETS["logo"]["formats"],
            key="batch_logo_formats_auto",
        )
    else:
        photo_formats = st.multiselect(
            "Output formats",
            PHOTO_FORMATS,
            default=PRESETS[mode]["formats"],
            key="batch_photo_formats",
        )
        logo_formats = []
    quality = st.slider("Quality", 40, 100, 75, key="batch_q")
    include_svg = st.checkbox("Include SVG files", value=True)
    include_full = st.checkbox(
        "Also keep original dimensions",
        value=False,
        disabled=mode == "logo",
        help="Also export a full-size file at the source width and height (in addition to preset widths).",
    )

    if not folder:
        return
    path = Path(folder).expanduser()
    if not path.is_dir():
        st.error("That folder does not exist.")
        return

    files = collect_image_files([path], include_svg=include_svg)
    if not files:
        st.warning("No supported images in that folder.")
        return
    st.write(f"Found **{len(files)}** file(s).")

    rows = []
    for file_path in files:
        try:
            _, report = analyze_path(file_path)
            rows.append(
                {
                    "file": report.name,
                    "kind": report.kind,
                    "size": report.file_size_label,
                    "pixels": f"{report.width}×{report.height}",
                    "preset": report.recommended_preset,
                }
            )
        except Exception as exc:
            rows.append({"file": file_path.name, "kind": "error", "size": "—", "pixels": "—", "preset": str(exc)})
    st.dataframe(rows, hide_index=True, use_container_width=True)

    formats_ready = bool(logo_formats) if mode == "logo" else bool(photo_formats)
    if mode == "auto":
        formats_ready = bool(photo_formats or logo_formats)

    if st.button("Process folder", type="primary", disabled=not formats_ready):
        produced: list[EncodedFile] = []
        errors = []
        for file_path in files:
            try:
                image, report = analyze_path(file_path)
                stem = file_path.stem
                use_logo = mode == "logo" or (mode == "auto" and report.kind == "logo")
                if use_logo:
                    if not logo_formats:
                        continue
                    batch_files = logo_pack_from_image(
                        image, stem, formats=logo_formats, quality=quality
                    )
                else:
                    if not photo_formats:
                        continue
                    preset = PRESETS["hero" if mode == "auto" else mode]
                    batch_files = encode_photo_variants(
                        image,
                        stem,
                        formats=photo_formats,
                        widths=preset["widths"],
                        quality=quality,
                        include_full=include_full,
                    )
                if output:
                    dest = Path(output).expanduser() / stem
                    write_encoded_files(batch_files, dest)
                else:
                    for item in batch_files:
                        produced.append(
                            EncodedFile(
                                name=f"{stem}/{item.name}",
                                data=item.data,
                                width=item.width,
                                height=item.height,
                                format=item.format,
                            )
                        )
            except Exception as exc:
                errors.append(f"{file_path.name}: {exc}")

        if errors:
            st.error("\n".join(errors))
        if output:
            st.success(f"Wrote files under {Path(output).expanduser()}")
        elif produced:
            _file_table(produced)
            _download_zip(produced, "batch-web-assets.zip")
            st.success(f"Generated {len(produced)} file(s).")


def main() -> None:
    st.title("Agency Image Kit")
    st.caption("Prepare photos, logos, favicons, and social images for client websites.")
    if not cairo_available():
        st.sidebar.warning(cairo_error_message())
    else:
        st.sidebar.success("SVG support is available.")

    optimize, logos, favicons, social, batch = st.tabs(
        ["Optimize", "Logos", "Favicons", "Social", "Batch"]
    )
    with optimize:
        page_optimize()
    with logos:
        page_logos()
    with favicons:
        page_favicons()
    with social:
        page_social()
    with batch:
        page_batch()


if __name__ == "__main__":
    main()
