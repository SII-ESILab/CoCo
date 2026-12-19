[Home](../../README.md) · [Guides](index.md) · [简体中文](../zh-CN/studio.md)

# Interactive Studio

## CityNav

For a CPU session, run `coco studio` and open [the local interface](http://127.0.0.1:8790/). Select a validation episode, CoCo, and headless mode. Load the task and step once. The trajectory panel shows candidates and the executed path. The skill panel shows the active function and motion parameters.

With the [camera runtime](setup.md), manage the renderer and WebSocket server together.

```bash
bash scripts/studio_ctl.sh start
bash scripts/studio_ctl.sh status
bash scripts/studio_ctl.sh logs web 30
bash scripts/studio_ctl.sh stop
```

Select RGB-D mode for camera observations. To edit skills, start with a local workspace. A fresh session uses the saved snapshot. Omit the variable for the read-only release.

```bash
COCO_STUDIO_REGISTRY="$PWD/.eden/workspace/studio.json" bash scripts/studio_ctl.sh start web
```

![CityNav Studio showing pedestrian detection, LiDAR, the selected trajectory and the active Python skill](../media/studio-en.jpg)

In validation episode `market-07-s06`, a pedestrian approaches from the front. [FrontObstacleCourtesySkill](../../coco/skills/library/social/front_obstacle_courtesy.py) limits speed. The camera, LiDAR plot and active code all show the same decision.

## ABotN-Bench

After [preparing the datasets](abotn.md), start a 3DGS service and open [the task browser](http://127.0.0.1:8792/). Choose a split, scene and task. Inspect three camera views, depth and the map. Manual exploration can move the camera independently. Start a fresh evaluation after exploring.

```bash
bash scripts/abotn_ctl.sh start
bash scripts/abotn_ctl.sh logs render
bash scripts/abotn_ctl.sh stop
```

## Ports and controls

| Service | CityNav | ABotN-Bench |
| --- | --- | --- |
| Web | `COAP_WEB_PORT=8790` | `ABOTN_WEB_PORT=8792` |
| Renderer | `COAP_RENDER_PORT=8771` | `ABOTN_RENDER_PORT=7036` |
| GPU | `COAP_RENDER_GPU=0` | `ABOTN_RENDER_GPUS=0` |
| Optional vLLM | `COAP_VLLM_PORT=8878` | `COAP_VLLM_PORT=8878` |

Both controllers accept `render`, `web` or `vllm` as an individual target. `start --with-vllm` adds the optional server for [language baselines](baselines.md). A healthy external endpoint is reused. Stop commands check the PID, start time and service token before signaling a process group.

The language button reloads the interface. Use `?lang=en` or `?lang=zh` to set the UI directly. Source code, task identifiers, raw logs and proper names keep their original text. Run these local development servers on trusted hosts. For remote use, keep loopback bindings and forward only the ports you need.
