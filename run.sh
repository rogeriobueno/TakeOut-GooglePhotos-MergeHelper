#!/bin/bash
# run.sh — Build and run the Google Takeout photo processor
#
# Usage:
#   ./run.sh --root /path/to/photos [--dry-run]
#
# Examples:
#   ./run.sh --root /mnt/photos --dry-run     # simulate without changing anything
#   ./run.sh --root /mnt/photos               # apply metadata for real

set -euo pipefail

IMAGE_NAME="google-photos-fix"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# --- Parse args ---
ROOT=""
DRY_RUN=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --root) ROOT="$2"; shift 2 ;;
        --dry-run) DRY_RUN="--dry-run"; shift ;;
        *) echo "Unknown argument: $1"; exit 1 ;;
    esac
done

if [[ -z "$ROOT" ]]; then
    echo "Usage: $0 --root /path/to/photos [--dry-run]"
    exit 1
fi

ROOT="$(realpath "$ROOT")"

if [[ ! -d "$ROOT" ]]; then
    echo "ERROR: directory not found: $ROOT"
    exit 1
fi

# --- Build ---
echo "🔨 Building Docker image '$IMAGE_NAME'..."
docker build -t "$IMAGE_NAME" "$SCRIPT_DIR"
echo "✓ Image built"
echo ""

# --- Run ---
echo "📷 Processing photos at: $ROOT"
[[ -n "$DRY_RUN" ]] && echo "   (DRY-RUN mode — no real changes)"
echo ""

docker run --rm \
    -v "$ROOT":/photos \
    "$IMAGE_NAME" \
    --root /photos \
    --log /photos/logs \
    $DRY_RUN
