[Home](../../README.md) · [Guides](index.md) · [简体中文](../zh-CN/baselines.md)

# Baseline adapters

Use `coco methods` to inspect [the evaluation catalog](../../baselines/catalog.py). The two CoCo commands use the same policy. `coap` requests rendered observations, while `coap-headless` runs without camera rendering. The 19 comparison methods are grouped below. Rates are the nominal decision frequencies at 20 simulation ticks per second. A model can refresh its prediction less often than the control loop.

| Methods | Default track | Inputs | Frequency |
| --- | --- | --- | ---: |
| `pure-pursuit`, `dwa`, `orca`, `mppi` | auto | Route, state and method-specific geometry or tracks | 10 Hz |
| `flowpilot` | A | Camera and point goal | 20 Hz |
| `citywalker`, `mbra`, `s2e-bc`, `socialnav` | A | Visual observations and local goal | 5 Hz |
| `x-navdp` | A | RGB-D and local goal | 10 Hz |
| `navgpt3-vla` | B | Camera and route instruction | 5 Hz |
| `gnm`, `vint`, `nomad` | C | Camera and ordered goal images | 4 Hz |
| `llm-agent` | auto | Text observations and language endpoint | 10 Hz |
| `vlm-agent`, `vlm-skill-agent`, `vlm-waypoints`, `navharness` | auto | Visual observations plus prompts or tool feedback | 10 Hz |

## Install only the families you need

Pure Pursuit and DWA work with the CPU installation. The optional installers target the [shared GPU runtime](setup.md) and place dependencies in its `baselines/` directory. Install CMake and a C++ toolchain for RVO2. Obtain any required model access from the upstream providers before fetching weights.

| Command | Components |
| --- | --- |
| `bash scripts/install_nav_baselines.sh` | RVO2, MPPI and visual navigation code |
| `bash scripts/install_nav_baselines.sh --weights` | Also download the GNM, ViNT and NoMaD checkpoints |
| `bash scripts/install_recent_nav_baselines.sh --cuda --x-navdp` | Four point-goal ONNX bundles, CUDA runtime and X-NavDP |
| `bash scripts/install_recommended_nav_baselines.sh socialnav navgpt3 navharness` | Install any listed subset by name |
| `bash scripts/install_recent_nav_baselines.sh --roam` and `bash scripts/install_recommended_nav_baselines.sh roam-san` | Optional semantic inspection in Studio |

## Short comparison runs

```bash
bash scripts/run_full_benchmark.sh --gpus 1 --method all-classic --cpu-workers 2 \
  --split validation --limit 2 --max-steps 10 --output .eden/results/classical
bash scripts/studio_ctl.sh start render
bash scripts/run_full_benchmark.sh --gpus 1 --method citywalker \
  --split validation --limit 1 --max-steps 10 --render-urls http://127.0.0.1:8771 \
  --output .eden/results/visual
bash scripts/studio_ctl.sh stop render
```

Language agents use an OpenAI-compatible endpoint. Set `--vlm-urls` and `--vlm-model` to the endpoint and served model name. For local vLLM, install it in a separate environment and set `VLLM_BIN` to its executable. `scripts/serve_vllm.sh` accepts `--model`, `--name`, `--gpu` and `--port`. Use a vision-capable model for image inputs.

## Add a method

Register its track, ticks and requirements in [the catalog](../../baselines/catalog.py). Connect construction in [build_policy](../../baselines/runner.py), reset all episode state between tasks and return an [ActionCommand](../../coco/types.py). Add the corresponding launcher group, [Studio metadata](../../citynav/studio/methods.py) and a deterministic adapter test. Verify both solo and multi-worker results with [the reporting commands](evaluation.md).
