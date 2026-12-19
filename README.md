<p align="right"><b>English</b> · <a href="README.zh-CN.md">简体中文</a></p>

<a href="https://sii-esilab.github.io/coco/">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/media/coco-still.webp">
    <img src="docs/media/coco.webp" width="100%" alt="CoCo · Code of Conduct — a robot navigating around people, a cyclist, a traffic light and roadworks">
  </picture>
</a>

<h2 align="center">Code-Only Policies for Embodied Urban Navigation</h2>

<p align="center">
  <a href="https://sii-esilab.github.io/coco/"><img src="docs/media/icons/globe.svg" height="17" width="17" alt="" align="absmiddle">&nbsp;Site</a> &nbsp; <a href="https://sii-esilab.github.io/coco/#resources"><img src="docs/media/icons/file.svg" height="17" width="17" alt="" align="absmiddle">&nbsp;Paper</a> &nbsp; <a href="https://sii-esilab.github.io/coco/#runs"><img src="docs/media/icons/play.svg" height="17" width="17" alt="" align="absmiddle">&nbsp;Runs</a> &nbsp; <a href="https://sii-esilab.github.io/coco/#play"><img src="docs/media/icons/pad.svg" height="17" width="17" alt="" align="absmiddle">&nbsp;Play</a> &nbsp; <a href="docs/en/index.md"><img src="docs/media/icons/page.svg" height="17" width="17" alt="" align="absmiddle">&nbsp;Docs</a>
</p>

A cyclist crosses just as the light turns green. **CoCo** waits at the curb until the cyclist passes. Its [34 Python skills](docs/en/skills.md) share a view of the street and adjust speed, clearance and lateral position together. A local planner turns those decisions into motion, with no language model in the control loop.

<table>
  <tr>
    <td align="center" width="25%"><a href="coco/skills/library/social/stationary_crowd_group_detour.py"><img src="docs/media/skills/group.webp" alt="Go around a group"><br><strong>Groups</strong></a></td>
    <td align="center" width="25%"><a href="coco/skills/library/social/fast_cyclist_evade.py"><img src="docs/media/skills/cyclist.webp" alt="Yield to a cyclist"><br><strong>Cyclists</strong></a></td>
    <td align="center" width="25%"><a href="coco/skills/library/traffic/crosswalk_rule.py"><img src="docs/media/skills/crossing.webp" alt="Wait at a red light"><br><strong>Signals</strong></a></td>
    <td align="center" width="25%"><a href="coco/skills/library/geometry/sidewalk_clutter_slalom.py"><img src="docs/media/skills/clutter.webp" alt="Pass obstacles"><br><strong>Clutter</strong></a></td>
  </tr>
</table>

Select a scene to read the skill that handles it. The [architecture guide](docs/en/architecture.md) follows one control step and shows how a candidate skill is tested before it joins the library.

## <img src="docs/media/icons/code.svg" height="25" width="25" alt="" align="absmiddle"> Run your first route

On Linux, start with Python 3.11 or 3.12, Node.js 20+ and Git LFS. This CPU example skips the large rendering assets.

```bash
git lfs install
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/SII-ESILab/CoCo.git
cd CoCo
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
coco doctor
python examples/first_episode.py
```

`coco doctor` checks the simulator and takes one step. The [example](examples/first_episode.py) then prints the active skills and control commands at each step.

- **Studio** · Run `coco studio` and open [localhost:8790](http://127.0.0.1:8790/?lang=en). Choose headless mode for CPU, or [set up RGB-D rendering](docs/en/setup.md) and run `bash scripts/studio_ctl.sh start`.
- **WebGL** · Run `python tools/build_web.py`, open `dist/index.html` and drive with WASD.
- **Gymnasium** · Run `python examples/gymnasium_loop.py` to inspect observations and actions through the [Gymnasium API](citynav/gym/env.py).

## <img src="docs/media/icons/map.svg" height="25" width="25" alt="" align="absmiddle"> Explore CityNav

**CityNav** spans **2,800 tasks** across 134 scenes, three levels of route guidance and ten visual styles. The [one-minute FPV tour](https://sii-esilab.github.io/coco/#citynav) opens on three native UE5 maps and continues through procedural streets, from the waterfront to a rainy night market.

<table>
  <tr>
    <td align="center" width="33%">
      <a href="https://sii-esilab.github.io/coco/?tour=downtown#citynav">
        <picture>
          <source media="(prefers-reduced-motion: reduce)" srcset="docs/media/citynav/downtown.webp">
          <img src="docs/media/citynav/downtown-tour.webp" width="100%" alt="From a downtown intersection to a sidewalk café">
        </picture>
        <br><strong>Downtown</strong> · 00:00
      </a>
    </td>
    <td align="center" width="33%">
      <a href="https://sii-esilab.github.io/coco/?tour=jiading#citynav">
        <picture>
          <source media="(prefers-reduced-motion: reduce)" srcset="docs/media/citynav/jiading.webp">
          <img src="docs/media/citynav/jiading-tour.webp" width="100%" alt="Passing a bus on a tree-lined street after rain">
        </picture>
        <br><strong>Jiading</strong> · 00:10
      </a>
    </td>
    <td align="center" width="33%">
      <a href="https://sii-esilab.github.io/coco/?tour=campus#citynav">
        <picture>
          <source media="(prefers-reduced-motion: reduce)" srcset="docs/media/citynav/campus.webp">
          <img src="docs/media/citynav/campus-tour.webp" width="100%" alt="Descending toward a campus roundabout and crosswalk">
        </picture>
        <br><strong>Barcelona campus</strong> · 00:20
      </a>
    </td>
  </tr>
</table>

<p align="center">
  <a href="docs/en/citynav.md#visual-styles">
    <img src="docs/media/citynav/golden-hour.webp" width="24%" alt="Golden hour">
    <img src="docs/media/citynav/morning-mist.webp" width="24%" alt="Morning mist">
    <img src="docs/media/citynav/light-snow.webp" width="24%" alt="Light snow">
    <img src="docs/media/citynav/rainy-night.webp" width="24%" alt="Rainy night">
  </a>
</p>

Of the [500 test tasks](docs/en/citynav.md), 131 use native maps and 369 use procedural districts. To inspect an evaluation record, run up to 20 steps on each of two validation tasks.

```bash
coco evaluate --method coap-headless --split validation --limit 2 \
  --max-steps 20 --workers 2 --output .eden/results/quick/coap-headless
cat .eden/results/quick/coap-headless/_report/leaderboard.md
```

For [rendered evaluation](docs/en/evaluation.md), fetch the assets with `git lfs pull` and follow the [GPU setup guide](docs/en/setup.md). Use `coco methods` to list the 19 [baselines](docs/en/baselines.md) and their input requirements.

## <img src="docs/media/icons/track.svg" height="25" width="25" alt="" align="absmiddle"> ABotN-Bench

The [ABotN-Bench adapter](docs/en/abotn.md) runs the same skill library in 3D Gaussian reconstructions of indoor and outdoor scenes. Its 628 tasks span PointBench and POIBench. For POI runs, CoCo receives the entrance coordinates.

| [PointBench · Indoor](docs/en/abotn.md) | [PointBench · Outdoor](docs/en/abotn.md) | [POIBench · Entrance](docs/en/abotn.md) |
| :---: | :---: | :---: |
| [![An indoor hallway](docs/media/abotn/point-indoor.webp)](https://sii-esilab.github.io/coco/#runs) | [![A city intersection](docs/media/abotn/point-outdoor.webp)](https://sii-esilab.github.io/coco/#runs) | [![A storefront entrance](docs/media/abotn/poi-entrance.webp)](https://sii-esilab.github.io/coco/#runs) |

## <img src="docs/media/icons/stack.svg" height="25" width="25" alt="" align="absmiddle"> Repository guide

| Module | Start here |
| --- | --- |
| [`coco/`](coco/) | [Control loop and offline skill improvement](docs/en/architecture.md) · [Skill library](docs/en/skills.md) |
| [`citynav/`](citynav/) | [Simulation, sensors and tasks](docs/en/citynav.md) · [Studio](docs/en/studio.md) |
| [`evaluation/`](evaluation/) | [Metrics, scheduling and resuming runs](docs/en/evaluation.md) |
| [`baselines/`](baselines/) | [Model setup and controller interfaces](docs/en/baselines.md) |
| [`abotn_bench/`](abotn_bench/) | [Datasets, rendering and official evaluation](docs/en/abotn.md) |
| [`scripts/`](scripts/) · [`tools/`](tools/) | [Environment setup and launchers](docs/en/setup.md) |
| [`examples/`](examples/) · [`tests/`](tests/) | [Contributing and testing](CONTRIBUTING.md) |

CoCo source code is available under the [MIT License](LICENSE). See [third-party notices](THIRD_PARTY.md) for scene assets, media, model weights and datasets.
