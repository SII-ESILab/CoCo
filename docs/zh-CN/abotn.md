[首页](../../README.zh-CN.md) · [文档目录](index.md) · [English](../en/abotn.md)

# ABotN-Bench

[适配器](../../abotn_bench/agents/coap_agent.py)根据三视角 RGB-D 和里程计建立局部占据与语义地图。局部 A* 路径引导 CityNav 使用的同一套 CoCo 技能。适配器把控制量转换为评测器使用的航点格式，并结合已观测空间检查路径。

| 室外路口 | 室内过道 | 店铺入口 |
| :---: | :---: | :---: |
| ![室外路口](../media/abotn/point-outdoor.webp) | ![室内过道](../media/abotn/point-indoor.webp) | ![店铺入口](../media/abotn/poi-entrance.webp) |

在[实测回放](https://coco-nav.github.io/?lang=zh#runs)中选择 **ABotN-Bench**，在转弯处暂停，即可查看当步触发的技能和下一航点。

| 子集 | 任务数 | 目标 | 评分设置 |
| --- | ---: | --- | --- |
| `outdoor` | 225 | PointBench 室外 | 0.5 米，碰撞少于 3 次 |
| `indoor` | 240 | PointBench 室内 | 0.5 米，零碰撞 |
| `poi` | 163 | POIBench | 2 米，硬碰撞终止，按官方协议处理终点范围内的豁免 |

**POI 输入** · CoCo 获得入口坐标。报告 SR 与 SPL 时应标注这一输入。只给店名的方法还需要将语义目标定位到具体位置。到达阈值和占据膨胀参数见[子集配置](../../abotn_bench/config.py)。

## 准备评测器与场景

按[安装指南](setup.md)准备公共 GPU 环境。参考[官方说明](https://github.com/amap-cvlab/ABot-Navigation/tree/ABotN-Bench)，获取 [PointBench](https://huggingface.co/datasets/acvlab/ABotN-PointBench) 和 [POIBench](https://huggingface.co/datasets/acvlab/ABotN-POIBench)，保留原始解压目录。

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

安装脚本将官方评测器固定在 `2a0aefb56f1e2d315bba924239e9e8ad9dca9d92`，在临时副本中构建 CUDA 扩展。[索引工具](../../abotn_bench/datasets.py)检查任务数、占据图目录与高斯文件，在创建链接前核对同名场景的文件摘要。全套数据有 628 条任务、38 个不同的场景编号。只使用单个子集时，在索引和评测命令中都指定相同的 `--split outdoor` 等参数。

## 批量评测

在项目根目录的 Bash 中执行以下命令。首次运行使用空输出目录。

```bash
source tools/eden/env.sh
export PYTHONPATH="$CITYNAV_EDEN_ROOT/social/python:$PYTHONPATH"
"$EDEN_PY" -m coco abotn --gpus 0 --workers-per-gpu 1 --dry-run
"$EDEN_PY" -m coco abotn --gpus 0 --workers-per-gpu 1 --smoke
"$EDEN_PY" -m coco abotn --gpus 0 --workers-per-gpu 1 --output "$CITYNAV_EDEN_ROOT/results/abotn-full"
"$EDEN_PY" -m coco abotn --progress --output "$CITYNAV_EDEN_ROOT/results/abotn-full"
```

短测从每个子集选择一条官方任务。增加并发时可指定 `--gpus 0,1` 或提高 `--workers-per-gpu`。[调度器](../../abotn_bench/batch.py)为每个进程启动渲染服务并按场景分配任务。重复同一命令即可续跑。查看 `protocol.json`、`summary.json`、各子集目录与 `_logs/`。短测和全量运行应分开保存。

省略 `--output` 时，短测和全量评测分别写入 `$CITYNAV_EDEN_ROOT/results/abotn_bench/coco/smoke` 与 `$CITYNAV_EDEN_ROOT/results/abotn_bench/coco/full`。评测协议记录源码和实际加载技能的 SHA-256 校验值。

## 基线与交互评测

先安装[模型适配器和权重](baselines.md)，再在上面的 GPU 环境中复用实时渲染器运行单个方法。

```bash
bash scripts/abotn_ctl.sh start render
PYTHONPATH="$CITYNAV_EDEN_ROOT/baselines/python:$PYTHONPATH" \
  "$EDEN_PY" -m abotn_bench.eval_runner --split outdoor --method citywalker --max-tasks 1
bash scripts/abotn_ctl.sh stop render
```

交互控制见[工作台](studio.md)。界面将论文参考数据与本机运行结果分开显示。
