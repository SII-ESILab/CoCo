[Home](../../README.md) · [Guides](index.md) · [简体中文](../zh-CN/setup.md)

# Installation and runtime layout

| Target | Required locally |
| --- | --- |
| Controller, CPU simulator and tests | Python 3.11–3.12, Node.js ≥20, Git, Bash for launchers |
| Standalone driving | Python to build the page and a WebGL 2 browser to drive |
| GPU runtime | Linux x86-64, NVIDIA driver compatible with CUDA 12.8, `uv`, `curl`, Git LFS, C++ build tools |
| CityNav RGB-D | GPU runtime, Vulkan, CARLA 1.0 and a local UE 5.9 Linux editor with its bundled .NET tools |
| ABotN 3DGS | GPU runtime, matching CUDA toolkit including `nvcc`, official scenes and evaluator |

## CPU installation

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
node --version
coco doctor
python examples/gymnasium_loop.py
```

For an installation from a wheel, run `coco doctor` in a writable directory. The wheel contains the Python APIs, the simulation worker, tasks, controllers and UI files. Native renderer sources, asset pipelines and Bash launchers live in the source checkout.

## Shared GPU runtime

Use a dedicated writable directory on fast local storage. Omit the export to use `.eden/` inside the checkout. Keep the same setting for installation, workers and launchers.

```bash
export CITYNAV_EDEN_ROOT="$HOME/.cache/coco-nav"
bash tools/eden/prepare.sh env
bash tools/social/prepare.sh
bash scripts/setup_vision.sh
```

The first command installs a separate Python 3.12 runtime from [the rendering lockfile](../../citynav/render/requirements.lock). The other scripts add Gymnasium and fetch pinned snapshots of Grounding DINO Tiny and Mask2Former. Use `env` explicitly to install only the runtime from the Eden tool. For ABotN continue with [the 3DGS guide](abotn.md).

## CityNav camera services

Prepare a local UE 5.9 editor through your authorized distribution. Set `CITYNAV_UE_ROOT` to the folder containing `Engine/`. The CARLA installer reads the [pinned sources](../../assets/visual/native-city/sources.json). Include AdditionalMaps for Town_C.

```bash
git lfs pull
git lfs fsck
export CITYNAV_UE_ROOT=/path/to/UE_5.9
bash tools/visual/prepare-native-city.sh --additional-maps
bash tools/visual/prepare-ue.sh
bash scripts/studio_ctl.sh start render
curl -fsS http://127.0.0.1:8771/eden/health
bash scripts/studio_ctl.sh stop render
```

[The eight-GPU launcher](../../scripts/run_citynav_8gpu.sh) starts its own services. Stop the interactive renderer first if you need the same GPU. Model initialization, shader compilation and map loading can dominate the first episode.

## Storage and diagnostics

| Location inside the runtime | Contents |
| --- | --- |
| `python/`, `site-packages/`, `social/python/` | Managed interpreter and dependencies |
| `cache/`, `baselines/` | Model cache, upstream checkouts, weights and optional packages |
| `carla/`, `unreal/`, `junction/` | Maps, UE project, compiled module and OpenUSD |
| `abotn_bench/` | Evaluator, CUDA extensions and scene links |
| `run/`, `results/` | Service logs, PID files, episode outputs and reports |

To run a Python command with the GPU environment use a subshell. The environment setup changes the cache paths and Python module search path for the session.

```bash
(
  source tools/eden/env.sh
  export PYTHONPATH="$CITYNAV_EDEN_ROOT/social/python:$PYTHONPATH"
  "$EDEN_PY" -m coco doctor
)
```

If a renderer cannot open a mesh, check `git lfs ls-files` and `git lfs pull`. If native rendering fails, check the engine path, the CARLA release directory, Vulkan devices, and `bash scripts/studio_ctl.sh logs render`. Start with one GPU and one worker before increasing concurrency.
