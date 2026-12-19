#!/usr/bin/env bash
# Fetch the official evaluator separately from CoCo and build its CUDA renderer on demand.
set -euo pipefail
cd "$(dirname "$0")/.."
source tools/eden/env.sh
rev=2a0aefb56f1e2d315bba924239e9e8ad9dca9d92
runtime="$CITYNAV_EDEN_ROOT/abotn_bench"
repo="$runtime/ABot-Navigation"
case "${1:-}" in
  ""|--renderer) ;;
  *) echo "Usage: bash scripts/setup_abotn.sh [--renderer]" >&2; exit 2 ;;
esac
mkdir -p "$runtime"
if [[ ! -d "$repo/.git" ]]; then
  git clone --filter=blob:none --no-checkout --branch ABotN-Bench \
    https://github.com/amap-cvlab/ABot-Navigation.git "$repo"
  git -C "$repo" checkout --detach "$rev"
fi
if [[ "$(git -C "$repo" rev-parse HEAD)" != "$rev" ]]; then
  echo "Expected ABotN-Bench revision $rev at $repo. Choose an empty CITYNAV_EDEN_ROOT." >&2
  exit 1
fi
# The core environment already supplies OpenCV, NumPy and SciPy.
if ! "$EDEN_PY" -c 'import tqdm' 2>/dev/null; then
  uv pip install --python "$EDEN_PY" --target "$CITYNAV_EDEN_ROOT/site-packages" tqdm
fi
"$EDEN_PY" -c 'from abotn_bench.config import ensure_abotn_on_path; ensure_abotn_on_path(); from abotn_evaluator.point_goal.evaluator import PointGoalEvaluator'
if [[ "${1:-}" == --renderer ]]; then
  if [[ -x "${CUDA_HOME:-/usr/local/cuda}/bin/nvcc" ]]; then
    export CUDA_HOME="${CUDA_HOME:-/usr/local/cuda}"
    export PATH="$CUDA_HOME/bin:$PATH"
  fi
  command -v nvcc >/dev/null || { echo "Install the CUDA compiler for your PyTorch runtime." >&2; exit 1; }
  site="$runtime/render-site"
  export PYTHONPATH="$site:$PYTHONPATH"
  uv pip install --python "$EDEN_PY" --target "$site" --no-deps \
    flask==3.1.3 flask-cors==6.0.5 blinker==1.9.0 click==8.5.1 itsdangerous==2.2.0 werkzeug==3.1.9 \
    plyfile==1.1.5 e3nn==0.6.0 opt-einsum==3.4.0 opt-einsum-fx==0.1.4 \
    setuptools==84.2.1 wheel==0.48.0 ninja==1.13.2
  export PATH="$site/bin:$PATH"
  # Compile in a separate build directory. The upstream checkout remains unmodified.
  work="$(mktemp -d "$TMPDIR/abotn-build.XXXXXXXX")"
  trap 'rm -rf -- "$work"' EXIT
  cp -R "$repo/render_server/submodules/." "$work/"
  sed -i '1i#include <cstdint>' "$work/diff-plane-rasterization/cuda_rasterizer/rasterizer_impl.h"
  sed -i '1i#include <cfloat>' "$work/simple-knn/simple_knn.cu"
  export MAX_JOBS="${MAX_JOBS:-4}"
  for extension in diff-plane-rasterization simple-knn; do
    (cd "$work/$extension" && "$EDEN_PY" setup.py build_ext --build-lib "$site")
  done
  cp -R "$work/diff-plane-rasterization/diff_plane_rasterization/." "$site/diff_plane_rasterization/"
  "$EDEN_PY" -c 'import torch, diff_plane_rasterization, simple_knn._C, flask, e3nn, plyfile'
fi
printf 'ABotN-Bench %s ready in %s\n' "$rev" "$repo"
