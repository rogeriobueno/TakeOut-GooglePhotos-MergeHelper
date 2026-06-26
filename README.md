Google Photos Takeout Metadata Applier

This repository contains a small utility to apply metadata exported by Google Photos (Takeout) back to media files using exiftool.

Overview

- Script: google_photos_fix.py — scans a folder tree for media files (jpg, heic, mp4, mov, gif, webp) and tries to find the matching JSON files exported by Google Takeout. When found, it calls exiftool to apply GPS, timestamp and basic descriptive metadata.
- Container: Dockerfile — builds an Ubuntu-based image with exiftool and Python3.
- Helper: run.sh — builds the Docker image and runs the script (binds the photos directory into the container).

Quick start

Requirements:
- Docker (if using the provided Dockerfile/run.sh)
- Or: Python 3.x and exiftool installed on the host PATH

Build and run with Docker (example):

1. Place your Takeout photos folder at /path/to/photos (or any path you prefer).
2. Build and run (dry-run first):

   ./run.sh --root /path/to/photos --dry-run

3. If the dry-run looks good, run without --dry-run to actually write metadata:

   ./run.sh --root /path/to/photos

Flags

--root   Root folder that contains the Takeout export (required)
--log    Optional folder to save logs (default: <root>/logs)
--dry-run
         Simulate operations without modifying media files. Highly recommended for the first run.

Output

Logs are written to <root>/logs by default. The script also writes a JSON file with detailed errors when any items cannot be processed.

Privacy & sensitive data notice

The Takeout export and the script logs may contain personal data, such as:
- Folder names (album names, contact names) and file names
- Location/GPS coordinates embedded in metadata
- Timestamps and other metadata

Before publishing or pushing this repository publicly, remove or redact any exported logs (the logs/ directory), and avoid committing your actual photos or Takeout JSON files. The repository should only contain the script, Dockerfile, and non-sensitive examples.

If you want, I can help redact logs (replace personal folder names with placeholders) or generate a CSV of files that are missing JSON metadata.

License

MIT — use at your own risk. No warranty provided.
