# Photo Scout

A local photo culling assistant for PNG, JPEG and HEIC/HEIF collections, including folders synced with Google Drive. Group similar shots, flag possible blur, optionally assess closed eyes through NUS SoCLaaS, and record your own Keep / Reject decisions in a browser gallery.

**Original photos are only read. Reject is a label, never a deletion.**

## Quick start

Requires Python 3.11+ (tested locally with 3.14). In PowerShell:

```powershell
cd "D:\Projects\image scanner"
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python run.py
```

The launcher always passes `--browser.gatherUsageStats=false` and runs from the project folder, so usage statistics stay disabled even when started from another directory. The project configuration also disables usage statistics for direct Streamlit launches from this folder.

Open http://127.0.0.1:8501. Enter your local photo folder and a separate results folder, then click **Scan / refresh**. For Drive, install Drive for desktop and make the target folder **Available offline** first. The first download can dominate scan time.

The results folder must be outside the source folder, and vice versa. Default results live in `results/`, which Git ignores. Custom results folders also need to stay out of version control.

## Review workflow

1. Scan recursively for `.png`, `.jpg`, `.jpeg`, `.heic`, `.heif` (case insensitive).
2. Review similar groups side by side; photos are ordered by measured sharpness.
3. Adjust the blur cutoff using representative good and bad photos.
4. Enable optional SoCLaaS analysis to assess eyes and subject blur.
5. Filter by possible defects or decision, choose Keep / Reject / Undecided, and download a CSV.
6. Enter a destination under **Export Keep photos** and click the button to copy all current Keep photos, regardless of gallery filters. Original relative subfolders are preserved, so identical filenames from different folders stay separate. Choose a destination separate from both the originals and results. Missing destination folders are created as needed. Existing files are skipped without comparison or overwriting; choose a fresh folder for a clean selection. Changed or missing originals are reported as errors; rescan and review changed photos before exporting. Copies are byte-verified, and originals are never modified. File contents (including embedded metadata) are preserved; filesystem timestamps are not retained.

Decisions save immediately to `reviews.json`. Reload the same results folder to resume. A refreshed scan reuses measurements and AI assessments for unchanged files; changing a photo invalidates its decision. Renaming a photo creates a new review entry. Unreadable files appear in an error list; no-face photos remain valid candidates.

## SoCLaaS setup

Get a personal key through the [SoCLaaS portal](https://soclaas.comp.nus.edu.sg/) (portal access requires the NUS network). Enter the key in the sidebar or set `SOCLAAS_API_KEY` in your environment. Never commit keys. Click **Show available model capabilities** and select a model ID supporting image input; optionally set `SOCLAAS_MODEL`.

The fixed API endpoint is `https://soclaas-api.comp.nus.edu.sg/v1`. The tool uses `GET /models` and `POST /chat/completions`, with Base64 image input. Model capabilities and access depend on your account. Unsupported image inputs or malformed answers are reported, not interpreted as passing photos. Transient server errors are retried twice; completed assessments are saved after every photo. Runs are deliberately bounded by the sidebar batch size and can be resumed. Changing models triggers reassessment.

**Privacy:** Local scans make no AI calls. Enabling AI sends resized JPEG previews (up to 1600 pixels per edge, without EXIF) to SoCLaaS and its model infrastructure. Decide whether that is appropriate for the people and photos involved. Keys remain in process/session memory, never in result files. Results contain local paths and derived images: treat them as private. Do not expose this app to the public internet; it is intended for one local user. Streamlit is bound to loopback by the included configuration.

## How it works and limits

- SHA-256 identifies byte-identical files.
- A 64-bit difference hash and BK-tree search form near-duplicate groups. Low-contrast images are excluded from perceptual matching because their hashes are uninformative. Exact duplicates still group.
- Groups are connected components: A can resemble B and B resemble C without A resembling C. Higher distance thresholds increase false matches. Cropped or substantially reframed shots may not match; semantic scene clustering is not included.
- Blur score is variance of a discrete Laplacian on a normalized grayscale preview. It is a screening heuristic affected by texture, resolution and noise, not a calibrated quality probability.
- Eye assessment uses the selected vision model, not biometric identification. Small faces, sunglasses, occlusion, intentional closed eyes and large group photos can be ambiguous. Use the larger preview and original photo for final judgment. Eyes remain **not assessed** without AI.
- No automatic aesthetic selection or universal defect threshold. The sharpest measured shot is simply listed first.
- Scanning hashes every file to detect changes reliably. Very large collections, network drives and huge image files can take time. Pillow's decompression safeguards remain enabled. Scan errors are recorded without stopping the other photos.
- One browser/user per results folder; simultaneous writers are not supported. Disk writes use atomic replacement. Do not hand-edit manifests from untrusted sources.

## Repository layout

- `app.py`: local Streamlit gallery, filters, decisions, CSV export
- `scanner.py`: image measurements, similarity grouping, persistent scan cache, API integration
- `tests/`: generated-image tests; no personal photos or API keys needed
- `.github/workflows/tests.yml`: automated unit tests

```powershell
.venv\Scripts\python -m unittest discover -s tests -v
```

Live SoCLaaS calls are optional and are not part of the automated tests. Before a large collection, calibrate on 100–200 representative photos. The repository intentionally ships without personal images, API credentials, or a chosen license: add your preferred license before distributing it under specific terms.


## HEIC / HEIF support

HEIC and HEIF images are decoded using [pillow-heif](https://pillow-heif.readthedocs.io/en/latest/pillow-plugin.html). After updating the repository, install the updated requirements and restart the app:

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```

Click **Scan / refresh** to discover HEIC files in an existing collection. Review and SoCLaaS analysis use JPEG previews; **Export Keep photos** copies the original HEIC/HEIF file without conversion. Only the primary image is reviewed in multi-image containers; auxiliary depth images and Live Photo videos are not analyzed. High-bit-depth images use an 8-bit preview for analysis, which may differ from HDR display on your phone. Unreadable or unsupported HEIF variants appear in the scan error list.
