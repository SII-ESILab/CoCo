[首页](../../README.zh-CN.md) · [文档目录](index.md) · [English](../en/citynav.md)

# CityNav 仿真器与任务

[CityNav](../../citynav/sim/) 在统一的 JavaScript 仿真中推进机器人、行人、骑行者、车辆、信号、碰撞与任务时钟。[Node.js 工作进程](../../citynav/worker.mjs)为 Python 提供同步通信通道。相机服务按照物理步对应的场景快照出图。

## 任务清单

[任务清单](../../citynav/benchmark/episodes.json)包含 2,800 条任务，覆盖 134 个场景、16 个场景家族和 10 种视觉风格。训练、验证、测试分别为 2,000、300、500 条。测试集包含 131 条原生地图任务和 369 条程序化街区任务。记录包含固定 ID、随机种子、路线、引导、时间上限、规则标签和人流设置。

| 赛道 | 测试任务 | 引导 | 走廊宽度 |
| --- | ---: | --- | ---: |
| A | 235 | 稀疏合法路口航点 | 9.0 m |
| B | 179 | 粗略路线、街区地图和指令 | 6.5 m |
| C | 86 | 精确人行道与横道折线 | 1.8 m |

`--track auto` 使用每条任务预设的引导。强制指定赛道会改变所选任务的引导。若要选取特定子集，请使用 `--ids`。接入策略时，评分路线、仿真器内部状态和事件标签应留在策略输入之外。

## UE5 原生城市

三张 CARLA 原生地图提供七个街区，共 332 条任务。点击画面可直接跳到穿越机导览的对应章节。

| [市中心 · 00:00](https://coco-nav.github.io/?lang=zh&tour=downtown#citynav) | [嘉定 · 00:10](https://coco-nav.github.io/?lang=zh&tour=jiading#citynav) | [巴塞罗那校园 · 00:20](https://coco-nav.github.io/?lang=zh&tour=campus#citynav) |
| :---: | :---: | :---: |
| [![穿过高楼间的路口，绕过咖啡馆外的交谈人群](../media/citynav/downtown.webp)](https://coco-nav.github.io/?lang=zh&tour=downtown#citynav) | [![沿雨后的林荫道飞越公交车](../media/citynav/jiading.webp)](https://coco-nav.github.io/?lang=zh&tour=jiading#citynav) | [![从校园环岛俯冲至斑马线](../media/citynav/campus.webp)](https://coco-nav.github.io/?lang=zh&tour=campus#citynav) |
| `Town10HD_Opt` | `Town_C` | `Town15` |
| 247 条任务，其中 46 条测试任务 | 41 条任务，其中 41 条测试任务 | 44 条任务，其中 44 条测试任务 |
| `native-05-s14` | `native-06-s11` | `native-07-s17` |

在 [CityNav 工作台](studio.md)中选择测试集和 RGB-D 模式，选择上表中的任务 ID，即可从机器人视角观察咖啡馆外交谈的人群、迎面交会的行人和从身旁经过的骑行者。穿越机导览使用独立设计的相机路径和光照，行人与车辆由 CityNav 驱动。[策略回放](https://coco-nav.github.io/?lang=zh#runs)展示实际的控制决策。

## 视觉风格

导览从第 30 秒开始穿越程序化街区。下图展示论文中的十种 CityNav 视觉风格。

| 晨雾 | 晴日 | 正午 | 阴天 | 雨后 |
| :---: | :---: | :---: | :---: | :---: |
| ![晨雾](../media/citynav/morning-mist.webp) | ![晴日](../media/citynav/daylight.webp) | ![正午](../media/citynav/midday.webp) | ![阴天](../media/citynav/overcast.webp) | ![雨后](../media/citynav/after-rain.webp) |

| 日落 | 蓝调黄昏 | 晴夜 | 雨夜 | 小雪 |
| :---: | :---: | :---: | :---: | :---: |
| ![日落](../media/citynav/golden-hour.webp) | ![蓝调黄昏](../media/citynav/blue-hour.webp) | ![晴夜](../media/citynav/dry-night.webp) | ![雨夜](../media/citynav/rainy-night.webp) | ![小雪](../media/citynav/light-snow.webp) |

## 交互接口

- [WebGL](../../tools/build_web.py) 将本地模块、驾驶界面、纹理和许可声明打包为单个离线 HTML 文件。通过任务选择器更换机器人、天气和传感器布局。
- [CityNavSocialEnv](../../citynav/gym/env.py) 遵循 Gymnasium 接口。动作向量依次为油门、转向和制动。默认观测包含 361 束归一化激光量程与有效掩码、6 维 IMU、4 维 GPS、最多 64 个路线点与路线掩码。
- [策略适配器](../../coco/adapters/citynav_adapter.py) 通过 `reset` 和 `step` 提供带时间戳的观测与控制。连接渲染器后，默认相机套件包含 RGB 和米制深度。
- [CityNav 工作台](studio.md) 将策略与实时传感器连接。`city-native` 使用 CARLA，`city-ue` 使用虚幻引擎渲染程序化街区。

```bash
python tools/build_web.py
python examples/gymnasium_loop.py
python tools/social/check-env.py --steps 30
```

检查真实渲染传感器时，先启动[渲染器](setup.md)，再为最后一条命令追加 `--endpoint http://127.0.0.1:8771`。

## 几何与判定

[街区生成器](../../citynav/sim/urban-design.mjs)在按种子布置街道物件后，按 B2 机身占地修正净空。[任务构造器](../../citynav/sim/urban-episode.mjs)将任务专属过街规则限制在该任务内。修改场景后先在临时位置重新生成清单并比较。

```bash
node tools/benchmark-manifest.mjs .citynav-check.json
cmp .citynav-check.json citynav/benchmark/episodes.json
rm .citynav-check.json
```

[仿真引擎](../../citynav/sim/engine.mjs)要求在时限内依次经过必经点并进入目标区域。安全到达还要求安全分至少 70 且没有严重事件。[规则模块](../../citynav/sim/rules.mjs)覆盖碰撞、信号灯、停牌、学区横道、禁行区、速度和人群交互。统计口径见[评测说明](evaluation.md)。
