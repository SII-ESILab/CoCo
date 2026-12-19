#!/usr/bin/env bash
# Pin the camera models separately from language-model baselines.
set -euo pipefail
cd "$(dirname "$0")/.."
source tools/eden/env.sh
"$EDEN_PY" - <<'PY'
from huggingface_hub import snapshot_download
from pathlib import Path
import os

weights = Path(os.environ["CITYNAV_EDEN_ROOT"]) / "baselines" / "weights"
detector = "IDEA-Research/grounding-dino-tiny"
segmenter = "facebook/mask2former-swin-large-mapillary-vistas-semantic"
detector_snapshot = snapshot_download(detector, revision="a2bb814dd30d776dcf7e30523b00659f4f141c71",
                                      allow_patterns=["*.json", "vocab.txt", "*.safetensors", "tokenizer.model"])
snapshot_download(segmenter, revision="4772b6bf101d91f2534c106dc524d906aeb3c68a",
                  local_dir=weights / segmenter.split("/")[1],
                  allow_patterns=["config.json", "preprocessor_config.json", "model.safetensors"])
print(f"Detector {detector_snapshot}")
print(f"Segmentation weights {weights}")
PY
