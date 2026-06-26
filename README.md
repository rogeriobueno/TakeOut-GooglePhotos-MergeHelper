# Google Photos Takeout Metadata Applier

Apply metadata exported by Google Photos (Takeout) back to your media files using exiftool.

Features

- Scans a directory tree for media (jpg, heic, png, mp4, mov, gif, webp).
- Matches Google Takeout per-file JSON metadata and applies GPS, timestamps and descriptions via exiftool.
- Supports a safe --dry-run mode to preview changes.
- Comes with a Dockerfile for reproducible runs.

Requirements

- Docker (recommended) or
- Python 3.x and exiftool available on the host PATH

Quick start — Docker (recommended)

1. Place your Takeout export under a folder, e.g. /path/to/photos

2. Build and run in dry-run mode (no changes):

```bash
./run.sh --root /path/to/photos --dry-run
```

3. If the dry-run output looks good, run for real:

```bash
./run.sh --root /path/to/photos
```

Quick start — Local (no Docker)

Install exiftool and run with Python:

```bash
# Make sure exiftool is installed and on PATH
python3 google_photos_fix.py --root /path/to/photos --log /path/to/photos/logs --dry-run
```

Modes

- --dry-run: Simulates exiftool commands and prints what would be changed. Use this first.
- Live run (no --dry-run): Invokes exiftool and overwrites metadata in-place.

Logs and outputs

- By default logs are written to <root>/logs. A JSON with detailed errors is produced when items cannot be processed.

Privacy & sensitive data

Google Takeout exports and the generated logs may contain personal data (album/folder names, file names, GPS coordinates, timestamps). Before publishing this repository or pushing it to a public GitHub:

- Do NOT commit your photos, Takeout JSONs, or raw logs.
- Use .gitignore (included) to block common media and log files.
- Redact or remove any logs that contain personal folder names or GPS data.

Repository contents

- google_photos_fix.py — main script
- Dockerfile — container image with exiftool + Python
- run.sh — helper to build and run the Docker image
- README.md — this file
- .gitignore — prevents committing media and logs

Contributing & support

If you need help sanitizing logs or generating a CSV of files missing JSON metadata, open an issue or ask here — helper scripts can be added to assist with redaction and reporting.

License

MIT — use at your own risk. No warranty provided.
