#!/usr/bin/env python3
"""
iphone_convert.py - Convert iPhone photos/videos into standard formats.

  .HEIC / .HEIF            -> .jpg  (keeps EXIF data: date taken, GPS, camera)
  .MOV / .M4V / .3GP       -> .mp4  (H.264 video + AAC audio, plays everywhere)
  .JPG / .PNG / .GIF / .MP4 -> copied as-is
  .AAE                     -> skipped (iPhone edit sidecar files, useless off-iPhone)

Your original files are never modified or deleted.

Requirements:
  pip install pillow pillow-heif
  ffmpeg on your PATH  (Windows: winget install ffmpeg | Mac: brew install ffmpeg)

Usage:
  python iphone_convert.py <input_folder> [output_folder] [options]

Examples:
  python iphone_convert.py "C:/Users/me/Pictures/iPhone"
  python iphone_convert.py ~/Pictures/iPhone ~/Pictures/Converted --quality 95
"""

import argparse
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

IMAGE_EXTS = {".heic", ".heif"}
VIDEO_EXTS = {".mov", ".m4v", ".3gp", ".hevc"}
COPY_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".mp4", ".webp", ".bmp", ".tif", ".tiff"}
SKIP_EXTS = {".aae"}


def check_requirements(need_images, need_videos):
    ok = True
    if need_images:
        try:
            import PIL  # noqa: F401
            import pillow_heif  # noqa: F401
        except ImportError:
            print("Missing Python packages. Run:  pip install pillow pillow-heif")
            ok = False
    if need_videos and not shutil.which("ffmpeg"):
        print("ffmpeg not found. Install it:")
        print("  Windows: winget install ffmpeg   (then reopen your terminal)")
        print("  Mac:     brew install ffmpeg")
        print("  Linux:   sudo apt install ffmpeg")
        ok = False
    return ok


def unique_path(path: Path) -> Path:
    """Avoid clobbering: IMG_0001.jpg -> IMG_0001_1.jpg if it already exists."""
    if not path.exists():
        return path
    i = 1
    while True:
        candidate = path.with_name(f"{path.stem}_{i}{path.suffix}")
        if not candidate.exists():
            return candidate
        i += 1


def copy_times(src: Path, dst: Path):
    """Keep the original file's modified date on the converted file."""
    st = src.stat()
    os.utime(dst, (st.st_atime, st.st_mtime))


def convert_image(src: Path, dst: Path, quality: int):
    from PIL import Image, ImageOps
    import pillow_heif

    pillow_heif.register_heif_opener()
    with Image.open(src) as img:
        exif = img.info.get("exif")
        icc = img.info.get("icc_profile")
        # Bake in rotation so the photo isn't sideways in some viewers
        img = ImageOps.exif_transpose(img)
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        kwargs = {"quality": quality, "optimize": True}
        if exif:
            # Orientation was applied above, so reset the tag to "normal"
            exif_obj = Image.Exif()
            exif_obj.load(exif)
            exif_obj[0x0112] = 1
            kwargs["exif"] = exif_obj.tobytes()
        if icc:
            kwargs["icc_profile"] = icc
        img.save(dst, "JPEG", **kwargs)


def convert_video(src: Path, dst: Path, crf: int):
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(src),
        "-map", "0:v:0", "-map", "0:a?",          # main video + audio if present
        "-map_metadata", "0",                     # keep creation date/location
        "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
        "-pix_fmt", "yuv420p",                    # max compatibility (also handles HDR/10-bit)
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart+use_metadata_tags",
        str(dst),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        if dst.exists():
            dst.unlink()
        raise RuntimeError(result.stderr.strip() or "ffmpeg failed")


def process(src: Path, in_root: Path, out_root: Path, args):
    rel = src.relative_to(in_root)
    ext = src.suffix.lower()
    out_dir = (out_root / rel.parent) if not args.flat else out_root
    out_dir.mkdir(parents=True, exist_ok=True)

    if ext in IMAGE_EXTS:
        target = out_dir / (src.stem + ".jpg")
        action = "photo"
    elif ext in VIDEO_EXTS:
        target = out_dir / (src.stem + ".mp4")
        action = "video"
    elif ext in COPY_EXTS:
        target = out_dir / src.name
        action = "copy"
    else:
        return "skipped", src, None

    if target.exists() and not args.overwrite:
        if args.skip_existing:
            return "exists", src, target
        target = unique_path(target)

    if action == "photo":
        convert_image(src, target, args.quality)
    elif action == "video":
        convert_video(src, target, args.crf)
    else:
        shutil.copy2(src, target)
        return "copied", src, target

    copy_times(src, target)
    return "converted", src, target


def main():
    p = argparse.ArgumentParser(description="Convert iPhone HEIC/MOV files to JPG/MP4.")
    p.add_argument("input", type=Path, help="Folder with your iPhone files")
    p.add_argument("output", type=Path, nargs="?",
                   help="Where to put converted files (default: <input>_converted)")
    p.add_argument("--quality", type=int, default=92, help="JPEG quality 1-100 (default 92)")
    p.add_argument("--crf", type=int, default=20,
                   help="Video quality, lower = better/bigger, 18-28 sensible (default 20)")
    p.add_argument("--flat", action="store_true", help="Put everything in one folder (no subfolders)")
    p.add_argument("--no-copy", action="store_true", help="Don't copy files that are already JPG/PNG/MP4")
    p.add_argument("--skip-existing", action="store_true",
                   help="Skip files already converted (handy for re-running)")
    p.add_argument("--overwrite", action="store_true", help="Overwrite existing output files")
    p.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2),
                   help="Files to process in parallel")
    args = p.parse_args()

    in_root = args.input.expanduser().resolve()
    if not in_root.is_dir():
        sys.exit(f"Not a folder: {in_root}")
    out_root = (args.output.expanduser().resolve() if args.output
                else in_root.with_name(in_root.name + "_converted"))
    if out_root == in_root or in_root in out_root.parents:
        sys.exit("Output folder must be outside the input folder.")

    files = [f for f in in_root.rglob("*") if f.is_file() and not f.name.startswith("._")]
    exts = {f.suffix.lower() for f in files}
    if args.no_copy:
        files = [f for f in files if f.suffix.lower() not in COPY_EXTS]
    if not check_requirements(bool(exts & IMAGE_EXTS), bool(exts & VIDEO_EXTS)):
        sys.exit(1)

    todo = [f for f in files if f.suffix.lower() not in SKIP_EXTS]
    print(f"Found {len(files)} files ({len(files) - len(todo)} .AAE sidecars ignored)")
    print(f"Output: {out_root}\n")

    counts = {"converted": 0, "copied": 0, "exists": 0, "skipped": 0, "failed": 0}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(process, f, in_root, out_root, args): f for f in todo}
        for i, fut in enumerate(as_completed(futures), 1):
            src = futures[fut]
            try:
                status, _, target = fut.result()
                counts[status] += 1
                arrow = f" -> {target.name}" if target else ""
                print(f"[{i}/{len(todo)}] {status:9} {src.name}{arrow}")
            except Exception as e:
                counts["failed"] += 1
                print(f"[{i}/{len(todo)}] FAILED    {src.name}: {e}")

    print("\nDone! " + ", ".join(f"{v} {k}" for k, v in counts.items() if v))


if __name__ == "__main__":
    main()
