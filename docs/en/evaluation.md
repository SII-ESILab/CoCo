[Home](../../README.md) · [Guides](index.md) · [简体中文](../zh-CN/evaluation.md)

# CityNav evaluation

[The orchestrator](../../evaluation/orchestrator.py) selects episodes, creates a protocol record and distributes work. [The metrics module](../../evaluation/benchmark_metrics.py) converts episode records to a common schema. The [catalog](../../baselines/catalog.py) defines the default track, decision interval and renderer requirement for each method.

## Verify a run on CPU

```bash
bash scripts/run_full_benchmark.sh --gpus 1 --method coap-headless,pure-pursuit \
  --split validation --limit 2 --cpu-workers 2 --max-steps 10 \
  --output .eden/results/cpu-check
coco report --inputs .eden/results/cpu-check/coap-headless .eden/results/cpu-check/pure-pursuit \
  --out-dir .eden/results/cpu-check/report
```

These two methods run on CPU. The launcher uses `--gpus 1` as the scheduling width for this command. For an individual method, use `coco evaluate` with a dedicated output directory. For example,

```bash
coco evaluate --method coap-headless --split validation --ids campus-07-s15 \
  --record-trace --max-steps 30 --output .eden/results/campus/coap-headless
```

## Rendered protocol

After [setup](setup.md), check the schedule, run the eight-task validation smoke test, then run the full test split.

```bash
bash scripts/run_citynav_8gpu.sh --dry-run
bash scripts/run_citynav_8gpu.sh --smoke --gpu-ids 0
bash scripts/run_citynav_8gpu.sh
```

The full launcher requires eight distinct visible physical GPU indices and defaults to two render replicas per rendering GPU. It checks the 500 task IDs and track counts, uses Go2, exact pose, cinematic lighting, two simulation ticks per action, a 6,000-step cap, and step-locked time. The smoke command accepts fewer GPUs and limits each task to 10 decisions. Its records exercise the stack, including timeouts.

For a different machine size, use the general launcher. Pin physical devices with `--gpu-ids`. `--render-urls` reuses an existing service. Keep one output directory per protocol and method set.

```bash
bash scripts/run_full_benchmark.sh --gpus 1 --method coap --split validation \
  --ids campus-07-s15 --presentation cinematic --record-trace \
  --render-urls http://127.0.0.1:8771 --output .eden/results/camera-check
```

By default, `run_citynav_8gpu.sh` writes to `$CITYNAV_EDEN_ROOT/results/citynav/test` or `$CITYNAV_EDEN_ROOT/results/citynav/smoke`. It checks the source checksum before resuming and the skill checksum in each completed episode.

### Scheduling and resumption

Re-run the same command with the same `--output`. The scheduler filters finished episodes, groups native scenes to limit map reloads and shares queued work across workers. It compares task IDs, simulator and policy digests, the manifest, clock, robot, step limit and options with `_protocol.json`. Each finished `result.json` has a checksum in `.done`. A completed failure remains scored. Move a damaged episode folder outside the results tree before retrying. Use a new directory if the protocol changed.

`coco evaluate` writes `_report/` inside its method folder. The multi-method launcher writes `report/` at the run root. Both produce `benchmark_summary.json`, `leaderboard.md` and `leaderboard.tex`. Use `--record-trace` for CoCo decisions and sampled frames. Never aggregate overlapping runs of the same method.

### Reading a trace

| Plaza | Fog at a crossing | Boulevard at night |
| :---: | :---: | :---: |
| ![Plaza](../media/citynav/plaza-08-s08.webp) | ![Fog at a crossing](../media/citynav/clinic-08-s19.webp) | ![Boulevard at night](../media/citynav/boulevard-08-s09.webp) |

In the [CityNav replays](https://coco-nav.github.io/#runs), jump to a crossing and pause. Compare the trajectory with the active skills, then inspect `trace.jsonl.gz` from your own run to follow the same sequence step by step.

## Reading metrics

| Group | Fields and interpretation |
| --- | --- |
| Completion | SR is safe arrival, ARR includes unsafe arrivals. SPL is mean safe success weighted by reference length divided by the larger of reference and traveled length. Prog is progress and NE is remaining distance in meters. |
| Compliance | Score averages the safety score. ZCR counts tasks without critical events. CR counts tasks with collisions and splits them by static objects, pedestrians, bicycles and vehicles. JWR, SVR and TOR cover jaywalking, signal or rule violations and timeouts. |
| Social | PS measures personal-space exposure in person-seconds. NM, GCR and SoftV count near misses, group intrusions and soft violations per episode. |
| Motion | Jerk, Rev, YawF and Revisit describe acceleration changes, reversals, heading oscillations and repeated visits where the adapter records them. |
| Cost | StepMs and P95Ms average per-episode mean and 95th-percentile policy time. DelayTicks counts latency ticks. VlmCalls, VlmTokens and WallS report model usage and wall time. |

With SR and ZCR in percent, Score on a 0–100 scale and SPL in [0, 1], the CityNav Composite Index is

```text
CNI = clip((7 × SR + 3 × 100 × SPL + 5 × Score + 3 × ZCR) / 18, 0, 100)
```

Use the per-track, backend and difficulty breakdowns in the JSON. Record the input modalities, guidance, checkpoint, pose noise, rendering mode, tick rate and clock when comparing methods. In `realtime` the previous command advances the world during inference delay. In `step-locked` the world waits.
