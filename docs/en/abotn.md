[Home](../../README.md) · [Guides](index.md) · [简体中文](../zh-CN/abotn.md)

# ABotN-Bench

[The adapter](../../abotn_bench/agents/coap_agent.py) builds a local occupancy and semantic map from three RGB-D views and odometry. A local A* route guides the same CoCo skills used in CityNav. The adapter converts commands to the evaluator's waypoint convention and checks the path against observed space.

| Outdoor crossing | Indoor hallway | POI entrance |
| :---: | :---: | :---: |
| ![Outdoor crossing](../media/abotn/point-outdoor.webp) | ![Indoor hallway](../media/abotn/point-indoor.webp) | ![POI entrance](../media/abotn/poi-entrance.webp) |

In [test replays](https://coco-nav.github.io/#runs), select **ABotN-Bench** and pause at a turn to inspect the active skills and the next waypoint.

| Split | Tasks | Goal | Scoring settings |
| --- | ---: | --- | --- |
| `outdoor` | 225 | PointBench Outdoor | 0.5 m, fewer than 3 collisions |
| `indoor` | 240 | PointBench Indoor | 0.5 m, zero collisions |
| `poi` | 163 | POIBench | 2 m, hard collision mode with the evaluator's terminal exemption |

**POI input** · CoCo receives the entrance coordinate. Report this input alongside SR and SPL. Methods that must identify a storefront from its name solve an additional grounding task. See [the split configuration](../../abotn_bench/config.py) for thresholds and occupancy dilation.

## Prepare the evaluator and scenes

Complete the shared runtime section of [setup](setup.md). Download [PointBench](https://huggingface.co/datasets/acvlab/ABotN-PointBench) and [POIBench](https://huggingface.co/datasets/acvlab/ABotN-POIBench) following the [upstream instructions](https://github.com/amap-cvlab/ABot-Navigation/tree/ABotN-Bench). Extract the original directories.

```text
$ABOTN_DATASET_ROOT/
├── ABotN-PointBench/
│   ├── Indoor/{annotations,occmaps}/
│   └── Outdoor/{annotations,occmaps}/
└── ABotN-POIBench/{annotations,occmaps}/
```

```bash
export ABOTN_DATASET_ROOT=/path/to/datasets
bash scripts/setup_abotn.sh --renderer
coco datasets --check
coco datasets
```

The installer pins the official evaluator to `2a0aefb56f1e2d315bba924239e9e8ad9dca9d92`. CUDA extension builds use a temporary copy of the upstream sources. [Indexing](../../abotn_bench/datasets.py) checks the task counts, occupancy folders and Gaussian files. It verifies the digests of shared scenes before creating links. The complete collection has 628 tasks and 38 distinct scene IDs. To use a single split, pass e.g. `--split outdoor` to both indexing and evaluation.

## Batch evaluation

Run the following in Bash from the checkout. Use an empty output directory on the first run.

```bash
source tools/eden/env.sh
export PYTHONPATH="$CITYNAV_EDEN_ROOT/social/python:$PYTHONPATH"
"$EDEN_PY" -m coco abotn --gpus 0 --workers-per-gpu 1 --dry-run
"$EDEN_PY" -m coco abotn --gpus 0 --workers-per-gpu 1 --smoke
"$EDEN_PY" -m coco abotn --gpus 0 --workers-per-gpu 1 --output "$CITYNAV_EDEN_ROOT/results/abotn-full"
"$EDEN_PY" -m coco abotn --progress --output "$CITYNAV_EDEN_ROOT/results/abotn-full"
```

The smoke test selects one official task per split. For more workers specify `--gpus 0,1` or increase `--workers-per-gpu`. [The scheduler](../../abotn_bench/batch.py) starts a renderer per worker and queues scene jobs. Repeat a command to resume. Inspect `protocol.json`, `summary.json`, the split subdirectories and `_logs/`. Keep smoke and full outputs separate.

When `--output` is omitted, the batch runner stores short and full runs under `$CITYNAV_EDEN_ROOT/results/abotn_bench/coco/smoke` and `$CITYNAV_EDEN_ROOT/results/abotn_bench/coco/full`. The protocol includes SHA-256 checksums of the source and the loaded skills.

## Baseline and live evaluation

Install the [model adapter and weights](baselines.md) first. To run a single method with the live renderer, use the GPU shell above.

```bash
bash scripts/abotn_ctl.sh start render
PYTHONPATH="$CITYNAV_EDEN_ROOT/baselines/python:$PYTHONPATH" \
  "$EDEN_PY" -m abotn_bench.eval_runner --split outdoor --method citywalker --max-tasks 1
bash scripts/abotn_ctl.sh stop render
```

See [Studio](studio.md) for interactive control. Published comparison rows in the dashboard are stored separately from local runs.
