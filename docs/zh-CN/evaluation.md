[首页](../../README.zh-CN.md) · [文档目录](index.md) · [English](../en/evaluation.md)

# CityNav 评测

[调度器](../../evaluation/orchestrator.py)选择任务、记录协议并分发工作。[指标模块](../../evaluation/benchmark_metrics.py)把逐任务结果转换成统一结构。[方法目录](../../baselines/catalog.py)定义各方法默认引导、决策间隔和渲染需求。

## 用 CPU 验证运行流程

```bash
bash scripts/run_full_benchmark.sh --gpus 1 --method coap-headless,pure-pursuit \
  --split validation --limit 2 --cpu-workers 2 --max-steps 10 \
  --output .eden/results/cpu-check
coco report --inputs .eden/results/cpu-check/coap-headless .eden/results/cpu-check/pure-pursuit \
  --out-dir .eden/results/cpu-check/report
```

这两个方法均使用 CPU。此命令的 `--gpus 1` 用于指定启动器的调度规模。也可以用 `coco evaluate` 为单一方法指定独立输出目录。

```bash
coco evaluate --method coap-headless --split validation --ids campus-07-s15 \
  --record-trace --max-steps 30 --output .eden/results/campus/coap-headless
```

## 渲染评测协议

完成[环境配置](setup.md)后，先检查调度计划，再运行 8 条验证任务的短测，最后运行完整测试集。

```bash
bash scripts/run_citynav_8gpu.sh --dry-run
bash scripts/run_citynav_8gpu.sh --smoke --gpu-ids 0
bash scripts/run_citynav_8gpu.sh
```

全量脚本需要 8 个可见且不同的物理 GPU 编号，每块渲染卡默认启动两个渲染副本。脚本校验 500 个任务编号与赛道数量，使用 Go2、精确位姿、电影光照、每次决策 2 个物理步、6,000 次决策上限和等待决策时钟。短测允许更少的卡，每条任务最多 10 次决策，用于验证包括超时在内的记录流程。

其他卡数可用通用启动器，`--gpu-ids` 指定物理设备，`--render-urls` 复用已启动的渲染器。为每种协议和方法组合设置独立输出目录。

```bash
bash scripts/run_full_benchmark.sh --gpus 1 --method coap --split validation \
  --ids campus-07-s15 --presentation cinematic --record-trace \
  --render-urls http://127.0.0.1:8771 --output .eden/results/camera-check
```

`run_citynav_8gpu.sh` 默认将正式评测和短测写入 `$CITYNAV_EDEN_ROOT/results/citynav/test` 与 `$CITYNAV_EDEN_ROOT/results/citynav/smoke`。脚本在续跑前比对源码校验值，结束时逐条核对技能校验值。

### 调度与续跑

使用相同的 `--output` 重复原命令即可续跑。调度器先过滤已完成任务，按原生场景分组以减少地图重载，其他任务可通过队列分配。程序与 `_protocol.json` 比较任务编号、仿真和策略摘要、任务清单、时钟、机器人、步数上限及选项。`.done` 保存已完成 `result.json` 的校验值。已完成的失败任务仍参与计分。损坏的任务目录需先移出结果树，协议改变时使用新目录。

`coco evaluate` 在方法目录中生成 `_report/`，多方法启动器在运行根目录中生成 `report/`。两者都输出 `benchmark_summary.json`、`leaderboard.md` 和 `leaderboard.tex`。使用 `--record-trace` 保存 CoCo 决策与抽样画面。请勿合并同一方法中重复的任务。

### 查看轨迹

| 广场 | 雾中路口 | 夜间主干道 |
| :---: | :---: | :---: |
| ![广场](../media/citynav/plaza-08-s08.webp) | ![雾中路口](../media/citynav/clinic-08-s19.webp) | ![夜间主干道](../media/citynav/boulevard-08-s09.webp) |

在 [CityNav 实测回放](https://coco-nav.github.io/?lang=zh#runs)中跳至路口并暂停，对照轨迹与触发的技能。对于本地运行，可在 `trace.jsonl.gz` 中逐步查看同类决策。

## 指标解读

| 分组 | 字段与含义 |
| --- | --- |
| 完成与效率 | SR 是安全到达率，ARR 也计入不安全到达。SPL 将安全成功标志乘以参考长度与参考、实际长度两者最大值之比，再取平均。Prog 是进度，NE 是剩余距离，单位为米。 |
| 安全与规则 | Score 是平均安全分，ZCR 是无严重事件任务占比，CR 是发生碰撞的任务占比，细分为静态物体、行人、自行车和机动车。JWR、SVR 和 TOR 分别统计违规横穿、信号或区域规则违规和超时。 |
| 社交 | PS 统计个人空间侵入的人秒数，NM、GCR 和 SoftV 分别为每任务近失碰、群体穿行和轻微违规的平均次数。 |
| 运动 | Jerk、Rev、YawF 和 Revisit 描述加速度变化、前后反向、航向振荡和区域重访。解释这些字段时需检查对应适配器的记录能力。 |
| 计算成本 | StepMs 和 P95Ms 分别对每任务的平均与第 95 百分位推理时间取平均。DelayTicks 记录延迟步数。VlmCalls、VlmTokens 和 WallS 统计模型调用、令牌与实际耗时。 |

SR 和 ZCR 用百分数，Score 范围为 0–100，SPL 为 0–1。CityNav 综合指数的定义为

```text
CNI = clip((7 × SR + 3 × 100 × SPL + 5 × Score + 3 × ZCR) / 18, 0, 100)
```

JSON 中还按赛道、后端与难度分组。比较方法时应记录输入模态、引导、权重、位姿噪声、渲染模式、控制频率与时钟。`realtime` 在推理延迟期间沿用上一条动作推进环境，`step-locked` 等待决策完成。
