#!/usr/bin/env python3
"""
google_photos_fix.py
Apply metadata from Google Takeout JSONs to photos/videos using exiftool via subprocess (designed to run inside Docker).

Usage:
    python3 google_photos_fix.py --root /photos [--dry-run] [--log /photos/logs]
"""

import os
import re
import sys
import json
import logging
import argparse
import subprocess
from datetime import datetime
from pathlib import Path
from collections import defaultdict

# ---------------------------------------------------------------------------
# Configuração de logging
# ---------------------------------------------------------------------------

def setup_logging(log_dir: Path, dry_run: bool) -> logging.Logger:
    log_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    mode = "dryrun" if dry_run else "run"
    log_file = log_dir / f"google_photos_fix_{mode}_{ts}.log"

    fmt = "%(asctime)s [%(levelname)s] %(message)s"
    datefmt = "%Y-%m-%d %H:%M:%S"

    logging.basicConfig(
        level=logging.DEBUG,
        format=fmt,
        datefmt=datefmt,
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )
    logger = logging.getLogger("gphoto_fix")
    logger.info(f"Log started: {log_file}")
    logger.info(f"Mode: {'DRY-RUN (no changes)' if dry_run else 'LIVE (will write metadata)'}")
    return logger


# ---------------------------------------------------------------------------
# Encontrar o JSON correto para cada ficheiro de media
# ---------------------------------------------------------------------------

MEDIA_EXTS = {".jpg", ".jpeg", ".png", ".mp4", ".mov", ".gif", ".webp", ".heic"}

def find_json_for_media(media_path: Path) -> tuple[Path | None, str]:
    """
    Try to find the Google Takeout metadata JSON for a media file.
    Returns (json_path, reason) or (None, failure_reason).

    Enhanced strategy to cover common Takeout filename variants:
      - <full_name>.json (e.g. IMG_0001.HEIC.json)
      - <stem>.json (e.g. IMG_0001.json)
      - truncations used by Takeout
      - supplemental-metad(.json) variants
      - fallback: any JSON file that starts with <stem>
    """
    d = media_path.parent
    name = media_path.name          # foto.jpg
    stem = media_path.stem          # foto
    suffix = media_path.suffix      # .jpg

    candidates = []

    # 1. JSON com o nome completo (com extensão)
    candidates.append((d / f"{name}.json", "json_principal"))

    # 1b. JSON com apenas o stem (sem extensão) — muito comum no Takeout
    candidates.append((d / f"{stem}.json", "json_stem"))

    # 2. JSON principal truncado (Google Takeout limita a 51 chars)
    if len(name) > 51:
        truncated = name[:51]
        candidates.append((d / f"{truncated}.json", "json_principal_truncado"))

    # 3. Truncagem alternativa: stem truncado + suffix + .json
    if len(stem) > 47:
        t = stem[:47] + suffix
        candidates.append((d / f"{t}.json", "json_stem_truncado"))

    # 4. Supplemental sem numeração
    candidates.append((d / f"{name}.supplemental-metad.json", "supplemental"))

    # 5. Supplemental truncado
    if len(name) > 28:  # "foto.jpg.supplemental-metad.json" → nome base ≤ 28 para não truncar
        trunk = name[:28]
        candidates.append((d / f"{trunk}.supplemental-metad.json", "supplemental_truncado"))

    # 6. Verifica candidatos explícitos primeiro
    for path, reason in candidates:
        if path.is_file():
            return path, reason

    # 7. Fallback: procura qualquer ficheiro JSON que comece pelo stem (ex: IMG_0001* .json)
    try:
        for p in sorted(d.glob(f"{stem}*.json")):
            if p.is_file():
                # evita devolver ficheiros de álbum (metadata.json)
                if is_metadata_album(p):
                    continue
                return p, "json_glob"
    except Exception:
        # em ambientes com permissões restritas, glob pode falhar — ignorar
        pass

    return None, "sem_json"


def is_supplemental_numbered(path: Path) -> bool:
    """Return True if the file is a numbered supplemental JSON, e.g. .supplemental-metad(2).json"""
    return bool(re.search(r"supplemental-metad\(\d+\)\.json$", path.name))


def is_metadata_album(path: Path) -> bool:
    """Return True if the file is an album metadata.json (not a per-photo JSON)"""
    return path.name == "metadata.json"


# ---------------------------------------------------------------------------
# Aplicar metadados com exiftool
# ---------------------------------------------------------------------------

EXIFTOOL_TAGS = [
    "-GPSLatitude<GeoDataLatitude",
    "-GPSLongitude<GeoDataLongitude",
    "-GPSLatitudeRef<GeoDataLatitude",
    "-GPSLongitudeRef<GeoDataLongitude",
    "-GPSAltitude<GeoDataAltitude",
    # Timestamp: converte Unix epoch para formato EXIF
    r"-DateTimeOriginal<${PhotoTakenTimeTimestamp;use POSIX;$_=strftime('%Y:%m:%d %H:%M:%S',localtime($_))}",
    r"-CreateDate<${PhotoTakenTimeTimestamp;use POSIX;$_=strftime('%Y:%m:%d %H:%M:%S',localtime($_))}",
    r"-ModifyDate<${PhotoTakenTimeTimestamp;use POSIX;$_=strftime('%Y:%m:%d %H:%M:%S',localtime($_))}",
    "-ImageDescription<Description",
    "-Title<Title",
]

def run_exiftool(media_path: Path, json_path: Path, dry_run: bool, logger: logging.Logger) -> dict:
    """
    Call exiftool to apply metadata from json_path to media_path.
    Returns a dict with the result.
    """
    cmd = [
        "exiftool",
        f"-tagsfromfile", str(json_path),
        *EXIFTOOL_TAGS,
        "-overwrite_original",
        "-ignoreMinorErrors",
        "-m",           # ignora erros menores de validação
        str(media_path),
    ]

    if dry_run:
        logger.debug(f"  [DRY-RUN] cmd: {' '.join(cmd)}")
        return {"status": "dry_run", "stdout": "", "stderr": ""}

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60,
        )
        return {
            "status": "ok" if result.returncode == 0 else "error",
            "returncode": result.returncode,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip(),
        }
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "stdout": "", "stderr": "Timeout while running exiftool"}
    except FileNotFoundError:
        return {"status": "no_exiftool", "stdout": "", "stderr": "exiftool not found in PATH"}


# ---------------------------------------------------------------------------
# Processamento principal
# ---------------------------------------------------------------------------

def process(root: Path, dry_run: bool, logger: logging.Logger) -> dict:
    stats = defaultdict(int)
    errors = []

    all_media = []
    for dirpath, _, files in os.walk(root):
        for f in files:
            p = Path(dirpath) / f
            if p.suffix.lower() in MEDIA_EXTS:
                all_media.append(p)

    total = len(all_media)
    logger.info(f"Media files found: {total}")
    logger.info("=" * 60)

    for idx, media_path in enumerate(sorted(all_media), 1):
        rel = media_path.relative_to(root)
        logger.info(f"[{idx}/{total}] {rel}")

        json_path, reason = find_json_for_media(media_path)

        if json_path is None:
            logger.warning(f"  ⚠ JSON not found  → SKIPPED")
            stats["no_json"] += 1
            errors.append({"file": str(rel), "error": "no_json"})
            continue

        logger.info(f"  ✓ JSON ({reason}): {json_path.name}")
        result = run_exiftool(media_path, json_path, dry_run, logger)

        if result["status"] == "dry_run":
            logger.info(f"  → [DRY-RUN] nenhuma alteração feita")
            stats["dry_run"] += 1

        elif result["status"] == "ok":
            logger.info(f"  → Metadados aplicados com sucesso")
            if result["stdout"]:
                logger.debug(f"     exiftool: {result['stdout']}")
            stats["ok"] += 1

        else:
            logger.error(f"  ✗ Error ({result['status']}): {result['stderr']}")
            stats["error"] += 1
            errors.append({
                "file": str(rel),
                "json": json_path.name,
                "error": result["stderr"],
            })

    return {"stats": dict(stats), "errors": errors}


# ---------------------------------------------------------------------------
# Relatório final
# ---------------------------------------------------------------------------

def print_report(result: dict, log_dir: Path, logger: logging.Logger):
    stats = result["stats"]
    errors = result["errors"]
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    logger.info("")
    logger.info("=" * 60)
    logger.info("FINAL REPORT")
    logger.info("=" * 60)
    logger.info(f"  ✓ Success:          {stats.get('ok', 0)}")
    logger.info(f"  ⏭ Dry-run:          {stats.get('dry_run', 0)}")
    logger.info(f"  ⚠ No JSON:          {stats.get('no_json', 0)}")
    logger.info(f"  ✗ Errors:           {stats.get('error', 0)}")
    logger.info("=" * 60)

    if errors:
        error_file = log_dir / f"errors_{ts}.json"
        with open(error_file, "w", encoding="utf-8") as f:
            json.dump(errors, f, ensure_ascii=False, indent=2)
        logger.info(f"Detailed errors saved to: {error_file}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Apply Google Takeout metadata to photos using exiftool"
    )
    parser.add_argument(
        "--root", required=True,
        help="Root folder of Google Takeout photos (e.g. /photos)"
    )
    parser.add_argument(
        "--log", default=None,
        help="Folder to save logs (default: <root>/logs)"
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Simulate without making real changes"
    )
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"ERROR: directory not found: {root}", file=sys.stderr)
        sys.exit(1)

    log_dir = Path(args.log).resolve() if args.log else root / "logs"
    logger = setup_logging(log_dir, args.dry_run)

    logger.info(f"Root directory: {root}")
    result = process(root, args.dry_run, logger)
    print_report(result, log_dir, logger)


if __name__ == "__main__":
    main()
