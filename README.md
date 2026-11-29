# iPhone Convert

Turns the odd file formats that come off an iPhone into normal ones that open everywhere.

| iPhone file | Becomes | Notes |
|---|---|---|
| `.HEIC` / `.HEIF` (photos) | `.jpg` | Keeps date taken, GPS location and camera info. Photos are rotated the right way up. |
| `.MOV` / `.M4V` / `.3GP` (videos) | `.mp4` | H.264 video + AAC audio. Keeps the recording date. |
| `.JPG` / `.PNG` / `.GIF` / `.MP4` etc. | copied as-is | Already standard, so nothing to convert. |
| `.AAE` | skipped | iPhone edit-history files. Useless off the iPhone. |

**Your original files are never changed or deleted.** Everything is written to a separate output folder.

---

## One-time setup

You only need to do this once per computer.

1. **Python 3** — check you have it with `python --version` (or `python3 --version` on Mac/Linux). If not, get it from [python.org](https://www.python.org/downloads/).

2. **Python packages** (needed for photos):
   ```bash
   pip install pillow pillow-heif
   ```

3. **ffmpeg** (needed for videos):
   - Windows: `winget install ffmpeg` — then close and reopen your terminal
   - Mac: `brew install ffmpeg`
   - Linux: `sudo apt install ffmpeg`

   Check it worked with `ffmpeg -version`.

If something's missing, the script tells you what to install before it starts.

---

## How to run it

Open a terminal in the folder where `iphone_convert.py` lives, then:

```bash
python iphone_convert.py "<folder with your iPhone files>"
```

On Mac/Linux, use `python3` instead of `python`.

**Example (Windows):**
```bash
python iphone_convert.py "C:/Users/you/Pictures/iPhone"
```
Converted files go into a new folder next to it: `C:/Users/you/Pictures/iPhone_converted`.

**Choosing where the output goes:** add a second folder path.
```bash
python iphone_convert.py "C:/Users/you/Pictures/iPhone" "D:/Photos/Converted"
```

> Tip: put quotes around folder paths, especially if they contain spaces.
> Tip: on Windows you can drag a folder onto the terminal window to paste its path.

The output folder must be **outside** the input folder.

---

## Options (flags)

Flags go after the folder path(s). You can combine as many as you like.

| Flag | What it does | When to use it |
|---|---|---|
| `--skip-existing` | Skips files that were already converted in the output folder. | Re-running after it was stopped partway, or after adding new photos to the same folder. **Use this most of the time when re-running.** |
| `--overwrite` | Replaces existing output files instead of making new copies. | You want to redo the conversion (e.g. with different quality settings). |
| `--flat` | Puts everything in one output folder instead of copying your subfolder structure. | You want all the photos in one place. |
| `--no-copy` | Leaves out files that were already JPG/PNG/MP4 instead of copying them over. | You only want the converted files in the output. |
| `--quality N` | JPEG quality from 1–100. Default **92**. | `95` for top quality (bigger files), `85` to save space. |
| `--crf N` | Video quality. **Lower = better quality and bigger files.** Default **20**. | `18` = near-perfect, `23` = good and smaller, `28` = noticeably smaller and softer. |
| `--workers N` | How many files to process at once. Default is half your CPU cores. | Lower it (e.g. `1`) if your computer gets sluggish; raise it to go faster. |
| `-h` / `--help` | Shows the list of options. | When you forget this README exists. |

**What happens with duplicates?** If an output file with the same name already exists and you didn't use `--skip-existing` or `--overwrite`, the new one is saved with a number added (`IMG_0001_1.jpg`) so nothing gets lost.

---

## Common recipes

Convert a folder for the first time:
```bash
python iphone_convert.py "C:/Users/you/Pictures/iPhone"
```

Added more photos to the same folder later — only convert the new ones:
```bash
python iphone_convert.py "C:/Users/you/Pictures/iPhone" --skip-existing
```

Everything in one folder, highest quality:
```bash
python iphone_convert.py "C:/Users/you/Pictures/iPhone" --flat --quality 95 --crf 18
```

Just the converted files, smaller sizes:
```bash
python iphone_convert.py "C:/Users/you/Pictures/iPhone" --no-copy --quality 85 --crf 24
```

---

## Reading the output

While it runs you'll see one line per file:

```
[12/340] converted IMG_0012.HEIC -> IMG_0012.jpg
[13/340] copied    IMG_0013.PNG -> IMG_0013.PNG
[14/340] exists    IMG_0014.HEIC -> IMG_0014.jpg
[15/340] FAILED    IMG_0015.MOV: <reason>
```

- **converted** — turned into JPG/MP4
- **copied** — was already a standard format, copied over
- **exists** — already converted earlier, skipped (from `--skip-existing`)
- **skipped** — not a photo or video, ignored
- **FAILED** — something went wrong with that file. The rest still get processed. Usually the file is damaged or incomplete; try re-transferring it from your phone.

A summary prints at the end, e.g. `Done! 320 converted, 18 copied, 2 failed`.

---

## Good to know

- **Videos are slow.** Photos take a fraction of a second each; videos can take as long as (or longer than) the video itself. A big library may take a while, so leave it running.
- **You can stop it anytime** with `Ctrl+C`, then re-run with `--skip-existing` to pick up where you left off. (Delete the last file it was working on if it looks broken.)
- **Live Photos** come off the iPhone as a `.HEIC` plus a short `.MOV` with the same name. You'll get both a `.jpg` and a short `.mp4`. Delete the `.mp4`s if you don't want them.
- **HDR videos** are converted to normal (SDR) video so they play correctly everywhere. Colors may look slightly less punchy than on the iPhone.
- **Getting `.jpg` files from the start:** on the iPhone, *Settings → Camera → Formats → Most Compatible* makes it save JPG/H.264 instead of HEIC/HEVC (files will be larger). Or *Settings → Photos → Transfer to Mac or PC → Automatic* converts when transferring.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `Missing Python packages` | Run `pip install pillow pillow-heif` (try `pip3` or `python -m pip` if `pip` isn't found). |
| `ffmpeg not found` | Install ffmpeg (see setup), then **close and reopen** the terminal. |
| `python` is not recognized | Try `python3` or `py`. Or reinstall Python and tick "Add Python to PATH". |
| `Not a folder` | Check the path is right and wrapped in quotes. |
| Photos look sideways | Shouldn't happen, since the script rotates them, but let me know if it does. |
