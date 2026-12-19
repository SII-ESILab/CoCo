[首页](../../README.zh-CN.md) · [文档目录](index.md) · [English](../en/studio.md)

# 交互工作台

## CityNav

CPU 用户运行 `coco studio` 后打开[本地界面](http://127.0.0.1:8790/)。选择一条验证任务、CoCo 和无头模式，加载后单步推进。轨迹区显示候选路径和已执行轨迹，技能区显示当前函数与运动参数。

完成[相机环境配置](setup.md)后，可以统一管理渲染器和 WebSocket 服务。

```bash
bash scripts/studio_ctl.sh start
bash scripts/studio_ctl.sh status
bash scripts/studio_ctl.sh logs web 30
bash scripts/studio_ctl.sh stop
```

选择 RGB-D 模式查看相机观测。编辑技能时，启动服务并指定本地工作副本，新任务会读取保存的副本。省略该变量时使用只读发布库。

```bash
COCO_STUDIO_REGISTRY="$PWD/.eden/workspace/studio.json" bash scripts/studio_ctl.sh start web
```

![CityNav 工作台同步显示行人检测、激光雷达、规划轨迹和触发的 Python 技能](../media/studio-zh-CN.jpg)

在验证任务 `market-07-s06` 中，迎面走来的行人触发了[前方行人礼让技能](../../coco/skills/library/social/front_obstacle_courtesy.py)。相机画面、雷达轨迹与下方代码对应同一次减速决策。

## ABotN-Bench

[准备数据集](abotn.md)后启动三维高斯服务并打开[任务浏览页](http://127.0.0.1:8792/)。选择子集、场景和任务，查看三视角、深度和地图。手动漫游可以独立移动视角，探索结束后重新开始正式评测。

```bash
bash scripts/abotn_ctl.sh start
bash scripts/abotn_ctl.sh logs render
bash scripts/abotn_ctl.sh stop
```

## 端口和控制

| Service | CityNav | ABotN-Bench |
| --- | --- | --- |
| Web | `COAP_WEB_PORT=8790` | `ABOTN_WEB_PORT=8792` |
| Renderer | `COAP_RENDER_PORT=8771` | `ABOTN_RENDER_PORT=7036` |
| GPU | `COAP_RENDER_GPU=0` | `ABOTN_RENDER_GPUS=0` |
| Optional vLLM | `COAP_VLLM_PORT=8878` | `COAP_VLLM_PORT=8878` |

两个脚本都可以单独指定 `render`、`web` 或 `vllm`。`start --with-vllm` 会为[语言基线](baselines.md)增加可选服务。已就绪的外部服务可以复用。停止命令在发送进程组信号前核对进程号、启动时间和服务标识。

语言按钮会重新加载界面。可以通过 `?lang=en` 或 `?lang=zh` 直接指定语言。源码、任务标识、原始日志和专有名称保留原文。这些本地开发服务面向可信环境。远程使用时，建议保留回环地址，只转发需要的端口。
