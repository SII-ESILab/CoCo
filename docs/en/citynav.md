[Home](../../README.md) · [Guides](index.md) · [简体中文](../zh-CN/citynav.md)

# CityNav simulator and tasks

[CityNav](../../citynav/sim/) advances the robot, pedestrians, cyclists, vehicles, signals, contacts and task clock in a common JavaScript simulation. [The Node.js worker](../../citynav/worker.mjs) provides a synchronous channel for Python. Camera services render a snapshot associated with the simulation tick.

## Task catalog

The [manifest](../../citynav/benchmark/episodes.json) contains 2,800 tasks across 134 scenes, 16 scene families and 10 visual looks. Training, validation and test contain 2,000, 300 and 500 tasks respectively. The test split includes 131 native and 369 procedural tasks. Each record has a stable ID, seed, route, guidance, time limit, rule tags and crowd specification.

| Track | Test tasks | Guidance | Corridor |
| --- | ---: | --- | ---: |
| A | 235 | Sparse legal junction waypoints | 9.0 m |
| B | 179 | Coarse route, district map and instructions | 6.5 m |
| C | 86 | Precise sidewalk and crossing polyline | 1.8 m |

`--track auto` uses the assignment in each episode. A forced track changes the guidance for the selected tasks. Use `--ids` to select a particular subset. Keep scoring routes, simulator internals and event labels out of policy inputs.

## Native UE5 maps

Three native CARLA maps cover seven districts and 332 tasks. Select a frame to jump to its chapter in the FPV tour.

| [Downtown · 00:00](https://coco-nav.github.io/?tour=downtown#citynav) | [Jiading · 00:10](https://coco-nav.github.io/?tour=jiading#citynav) | [Barcelona campus · 00:20](https://coco-nav.github.io/?tour=campus#citynav) |
| :---: | :---: | :---: |
| [![From a downtown intersection to a sidewalk café](../media/citynav/downtown.webp)](https://coco-nav.github.io/?tour=downtown#citynav) | [![Passing a bus on a tree-lined street after rain](../media/citynav/jiading.webp)](https://coco-nav.github.io/?tour=jiading#citynav) | [![Descending toward a campus roundabout and crosswalk](../media/citynav/campus.webp)](https://coco-nav.github.io/?tour=campus#citynav) |
| `Town10HD_Opt` | `Town_C` | `Town15` |
| 247 tasks · 46 test | 41 tasks · 41 test | 44 tasks · 44 test |
| `native-05-s14` | `native-06-s11` | `native-07-s17` |

In [CityNav Studio](studio.md), choose the test split and RGB-D mode. Use the IDs above to see a group outside a café, two-way pedestrian traffic and a passing cyclist through the robot’s camera. The tour uses a free camera and custom lighting with CityNav traffic and pedestrians. [Policy replays](https://coco-nav.github.io/#runs) show the actual control decisions.

## Visual styles

The tour enters the procedural districts at 00:30. The paper illustrates all ten CityNav styles below.

| Morning mist | Daylight | Midday | Overcast | After rain |
| :---: | :---: | :---: | :---: | :---: |
| ![Morning mist](../media/citynav/morning-mist.webp) | ![Daylight](../media/citynav/daylight.webp) | ![Midday](../media/citynav/midday.webp) | ![Overcast](../media/citynav/overcast.webp) | ![After rain](../media/citynav/after-rain.webp) |

| Golden hour | Blue hour | Dry night | Rainy night | Light snow |
| :---: | :---: | :---: | :---: | :---: |
| ![Golden hour](../media/citynav/golden-hour.webp) | ![Blue hour](../media/citynav/blue-hour.webp) | ![Dry night](../media/citynav/dry-night.webp) | ![Rainy night](../media/citynav/rainy-night.webp) | ![Light snow](../media/citynav/light-snow.webp) |

## Interfaces

- [WebGL](../../tools/build_web.py) bundles local modules, the driving UI, textures and notices into one offline HTML file. Use the task picker to change robot, weather and sensor layout.
- [CityNavSocialEnv](../../citynav/gym/env.py) follows the Gymnasium API. Its action vector is throttle, turn and brake. Default observations include 361 normalized LiDAR ranges and a validity mask, IMU (6), GPS (4), up to 64 route points and a route mask.
- [The policy adapter](../../coco/adapters/citynav_adapter.py) exposes timestamped observations and control through `reset` and `step`. Its default camera suite includes RGB and metric depth when a renderer supplies frames.
- [CityNav Studio](studio.md) connects the controller to live sensors. `city-native` routes to CARLA and `city-ue` renders procedural districts in Unreal Engine.

```bash
python tools/build_web.py
python examples/gymnasium_loop.py
python tools/social/check-env.py --steps 30
```

For a live sensor check, start the [renderer](setup.md) and pass `--endpoint http://127.0.0.1:8771` to the last command.

## Geometry and scoring

[Urban design](../../citynav/sim/urban-design.mjs) applies a clearance correction after seeded prop placement for the B2 footprint. [Episode construction](../../citynav/sim/urban-episode.mjs) keeps a task-specific crossing rule local to the task. To check the catalog after a change, regenerate to a temporary path and compare before replacing anything.

```bash
node tools/benchmark-manifest.mjs .citynav-check.json
cmp .citynav-check.json citynav/benchmark/episodes.json
rm .citynav-check.json
```

[The engine](../../citynav/sim/engine.mjs) requires ordered checkpoints and the goal region within the task limit. A safe arrival also needs at least 70 safety points and zero critical events. [Rules](../../citynav/sim/rules.mjs) cover contacts, signals, stop signs, school crossings, restricted space, speed and interactions. See [evaluation](evaluation.md) for aggregation.
