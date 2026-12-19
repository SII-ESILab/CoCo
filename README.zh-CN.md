<p align="right"><a href="README.md">English</a> · <b>简体中文</b></p>

<a href="https://coco-nav.github.io/?lang=zh">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/media/coco-still.webp">
    <img src="docs/media/coco.webp" width="100%" alt="CoCo · Code of Conduct，四足机器人依次应对人群、骑行者、信号灯和施工围挡">
  </picture>
</a>

<h2 align="center">代码驱动的室外社交导航</h2>

<p align="center">
  <a href="https://coco-nav.github.io/?lang=zh"><img src="docs/media/icons/globe.svg" height="17" width="17" alt="" align="absmiddle">&nbsp;主页</a> &nbsp; <a href="https://coco-nav.github.io/assets/papers/CoCo.pdf"><img src="docs/media/icons/file.svg" height="17" width="17" alt="" align="absmiddle">&nbsp;论文</a> &nbsp; <a href="https://coco-nav.github.io/?lang=zh#runs"><img src="docs/media/icons/play.svg" height="17" width="17" alt="" align="absmiddle">&nbsp;回放</a> &nbsp; <a href="https://coco-nav.github.io/?lang=zh#play"><img src="docs/media/icons/pad.svg" height="17" width="17" alt="" align="absmiddle">&nbsp;挑战</a> &nbsp; <a href="docs/zh-CN/index.md"><img src="docs/media/icons/page.svg" height="17" width="17" alt="" align="absmiddle">&nbsp;文档</a>
</p>

绿灯亮了，一辆自行车却正从斑马线前横穿。**CoCo** 让机器人留在路沿，等骑行者通过再起步。[34 项 Python 技能](docs/zh-CN/skills.md)共享对街道的感知，协同调节速度、间距和横向位置，再由局部规划器生成轨迹。在线控制无需调用语言模型。

<table>
  <tr>
    <td align="center" width="25%"><a href="coco/skills/library/social/stationary_crowd_group_detour.py"><img src="docs/media/skills/group.webp" alt="绕开交谈人群"><br><strong>人群</strong></a></td>
    <td align="center" width="25%"><a href="coco/skills/library/social/fast_cyclist_evade.py"><img src="docs/media/skills/cyclist.webp" alt="礼让骑行者"><br><strong>骑行者</strong></a></td>
    <td align="center" width="25%"><a href="coco/skills/library/traffic/crosswalk_rule.py"><img src="docs/media/skills/crossing.webp" alt="红灯前停车"><br><strong>信号灯</strong></a></td>
    <td align="center" width="25%"><a href="coco/skills/library/geometry/sidewalk_clutter_slalom.py"><img src="docs/media/skills/clutter.webp" alt="绕过路障"><br><strong>路障</strong></a></td>
  </tr>
</table>

点击上方任一场景，直接查看相应的技能源码。[架构指南](docs/zh-CN/architecture.md)介绍一次控制决策的全过程，以及新技能在加入技能库前如何接受验证。

## <img src="docs/media/icons/code.svg" height="25" width="25" alt="" align="absmiddle"> 跑通第一条路线

在 Linux 上准备 Python 3.11 或 3.12、Node.js 20 及以上版本和 Git LFS。这个示例用 CPU 即可运行，首次克隆会跳过大型渲染素材。

```bash
git lfs install
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/CoCo-Nav/CoCo.git
cd CoCo
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
coco doctor
python examples/first_episode.py
```

`coco doctor` 检查仿真环境并执行一步控制。[示例程序](examples/first_episode.py)随后逐步打印触发的技能和实际控制指令。

- **Studio** · 运行 `coco studio`，打开 [localhost:8790](http://127.0.0.1:8790/?lang=zh)，选择无头模式。需要 RGB-D 画面时，先[配置渲染环境](docs/zh-CN/setup.md)，再运行 `bash scripts/studio_ctl.sh start`。
- **WebGL** · 运行 `python tools/build_web.py`，打开 `dist/index.html`，用 WASD 驾驶。
- **Gymnasium** · 运行 `python examples/gymnasium_loop.py`，通过 [Gymnasium 接口](citynav/gym/env.py)查看观测和动作。

## <img src="docs/media/icons/map.svg" height="25" width="25" alt="" align="absmiddle"> 探索 CityNav

**CityNav** 包含 **2,800 条任务**，覆盖 134 个场景、三种路线引导和十种视觉风格。[一分钟穿越机导览](https://coco-nav.github.io/?lang=zh#citynav)先穿越三张 UE5 原生地图，再飞过海滨步道、老城和雨中的夜市。

<table>
  <tr>
    <td align="center" width="33%">
      <a href="https://coco-nav.github.io/?lang=zh&amp;tour=downtown#citynav">
        <picture>
          <source media="(prefers-reduced-motion: reduce)" srcset="docs/media/citynav/downtown.webp">
          <img src="docs/media/citynav/downtown-tour.webp" width="100%" alt="穿过高楼间的路口，绕过咖啡馆外的交谈人群">
        </picture>
        <br><strong>市中心</strong> · 00:00
      </a>
    </td>
    <td align="center" width="33%">
      <a href="https://coco-nav.github.io/?lang=zh&amp;tour=jiading#citynav">
        <picture>
          <source media="(prefers-reduced-motion: reduce)" srcset="docs/media/citynav/jiading.webp">
          <img src="docs/media/citynav/jiading-tour.webp" width="100%" alt="沿雨后的林荫道飞越公交车">
        </picture>
        <br><strong>嘉定</strong> · 00:10
      </a>
    </td>
    <td align="center" width="33%">
      <a href="https://coco-nav.github.io/?lang=zh&amp;tour=campus#citynav">
        <picture>
          <source media="(prefers-reduced-motion: reduce)" srcset="docs/media/citynav/campus.webp">
          <img src="docs/media/citynav/campus-tour.webp" width="100%" alt="从校园环岛俯冲至斑马线">
        </picture>
        <br><strong>巴塞罗那校园</strong> · 00:20
      </a>
    </td>
  </tr>
</table>

<p align="center">
  <a href="docs/zh-CN/citynav.md#视觉风格">
    <img src="docs/media/citynav/golden-hour.webp" width="24%" alt="金色黄昏">
    <img src="docs/media/citynav/morning-mist.webp" width="24%" alt="晨雾">
    <img src="docs/media/citynav/light-snow.webp" width="24%" alt="小雪">
    <img src="docs/media/citynav/rainy-night.webp" width="24%" alt="雨夜">
  </a>
</p>

在 [500 条测试任务](docs/zh-CN/citynav.md)中，131 条位于原生地图，369 条位于程序化街区。以下命令运行两条验证任务，每条最多 20 步，并打印评测记录。

```bash
coco evaluate --method coap-headless --split validation --limit 2 \
  --max-steps 20 --workers 2 --output .eden/results/quick/coap-headless
cat .eden/results/quick/coap-headless/_report/leaderboard.md
```

进行[正式渲染评测](docs/zh-CN/evaluation.md)前，先运行 `git lfs pull` 拉取素材，再按[环境指南](docs/zh-CN/setup.md)配置 GPU。运行 `coco methods` 可查看 19 种[对比方法](docs/zh-CN/baselines.md)及其输入要求。

## <img src="docs/media/icons/track.svg" height="25" width="25" alt="" align="absmiddle"> ABotN-Bench 真实场景重建

[ABotN-Bench 适配器](docs/zh-CN/abotn.md)在真实室内外场景的三维高斯重建中复用同一套技能。PointBench 和 POIBench 共 628 条任务，其中 POI 任务向 CoCo 提供入口坐标。

| [PointBench · 室内](docs/zh-CN/abotn.md) | [PointBench · 室外](docs/zh-CN/abotn.md) | [POIBench · 店铺入口](docs/zh-CN/abotn.md) |
| :---: | :---: | :---: |
| [![室内过道](docs/media/abotn/point-indoor.webp)](https://coco-nav.github.io/?lang=zh#runs) | [![城市路口](docs/media/abotn/point-outdoor.webp)](https://coco-nav.github.io/?lang=zh#runs) | [![店铺入口](docs/media/abotn/poi-entrance.webp)](https://coco-nav.github.io/?lang=zh#runs) |

## <img src="docs/media/icons/stack.svg" height="25" width="25" alt="" align="absmiddle"> 仓库导航

| 模块 | 阅读入口 |
| --- | --- |
| [`coco/`](coco/) | [控制循环与离线技能改进](docs/zh-CN/architecture.md) · [技能索引](docs/zh-CN/skills.md) |
| [`citynav/`](citynav/) | [仿真、传感器与任务](docs/zh-CN/citynav.md) · [Studio](docs/zh-CN/studio.md) |
| [`evaluation/`](evaluation/) | [指标、任务调度与断点续跑](docs/zh-CN/evaluation.md) |
| [`baselines/`](baselines/) | [模型安装与控制器接口](docs/zh-CN/baselines.md) |
| [`abotn_bench/`](abotn_bench/) | [数据准备、渲染与官方评测](docs/zh-CN/abotn.md) |
| [`scripts/`](scripts/) · [`tools/`](tools/) | [环境配置与启动脚本](docs/zh-CN/setup.md) |
| [`examples/`](examples/) · [`tests/`](tests/) | [贡献与测试指南](CONTRIBUTING.zh-CN.md) |

CoCo 自有代码采用 [MIT 许可](LICENSE)。场景素材、演示画面、模型权重与数据集的来源及条款见[第三方声明](THIRD_PARTY.zh-CN.md)。
