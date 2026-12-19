[首页](../../README.zh-CN.md) · [文档目录](index.md) · [English](../en/baselines.md)

# 基线适配器

用 `coco methods` 查看[评测方法目录](../../baselines/catalog.py)。CoCo 的两个命令共用同一套策略。`coap` 读取渲染观测，`coap-headless` 关闭相机渲染。下面列出 19 种对比方法。频率按每秒 20 个物理步折算，模型预测的刷新频率可以低于控制循环频率。

| 方法 | 默认引导 | 输入 | 频率 |
| --- | --- | --- | ---: |
| `pure-pursuit`、`dwa`、`orca`、`mppi` | auto | 路线、状态和各自使用的局部几何或跟踪结果 | 10 Hz |
| `flowpilot` | A | 相机和点目标 | 20 Hz |
| `citywalker`、`mbra`、`s2e-bc`、`socialnav` | A | 视觉观测和局部目标 | 5 Hz |
| `x-navdp` | A | RGB-D 和局部目标 | 10 Hz |
| `navgpt3-vla` | B | 相机和路线指令 | 5 Hz |
| `gnm`、`vint`、`nomad` | C | 相机和有序目标图 | 4 Hz |
| `llm-agent` | auto | 文本观测和语言模型服务 | 10 Hz |
| `vlm-agent`、`vlm-skill-agent`、`vlm-waypoints`、`navharness` | auto | 视觉观测、提示或工具反馈 | 10 Hz |

## 按需安装依赖

Pure Pursuit 和 DWA 可使用 CPU 环境。可选安装脚本基于[公共 GPU 环境](setup.md)，依赖放在其 `baselines/` 目录。RVO2 需要 CMake 和 C++ 编译工具。若上游模型需要授权，请先取得访问权限。

| 命令 | 组件 |
| --- | --- |
| `bash scripts/install_nav_baselines.sh` | RVO2、MPPI 与视觉导航代码 |
| `bash scripts/install_nav_baselines.sh --weights` | 额外下载 GNM、ViNT 和 NoMaD 权重 |
| `bash scripts/install_recent_nav_baselines.sh --cuda --x-navdp` | 四个点目标 ONNX 模型、CUDA 推理环境与 X-NavDP |
| `bash scripts/install_recommended_nav_baselines.sh socialnav navgpt3 navharness` | 可按需选择其中一个或多个名称 |
| `bash scripts/install_recent_nav_baselines.sh --roam` 和 `bash scripts/install_recommended_nav_baselines.sh roam-san` | 工作台的可选语义检查 |

## 短测示例

```bash
bash scripts/run_full_benchmark.sh --gpus 1 --method all-classic --cpu-workers 2 \
  --split validation --limit 2 --max-steps 10 --output .eden/results/classical
bash scripts/studio_ctl.sh start render
bash scripts/run_full_benchmark.sh --gpus 1 --method citywalker \
  --split validation --limit 1 --max-steps 10 --render-urls http://127.0.0.1:8771 \
  --output .eden/results/visual
bash scripts/studio_ctl.sh stop render
```

语言智能体使用 OpenAI 兼容服务。通过 `--vlm-urls` 和 `--vlm-model` 指定地址与服务模型名。使用本地 vLLM 时建议独立安装，并将 `VLLM_BIN` 指向可执行文件。`scripts/serve_vllm.sh` 支持 `--model`、`--name`、`--gpu` 和 `--port`。含图像的输入需要支持视觉的模型。

## 新增方法

在[方法目录](../../baselines/catalog.py)中登记引导、步长和依赖，在 [build_policy](../../baselines/runner.py) 中接入构造逻辑。每个任务开始时重置全部内部状态，返回 [ActionCommand](../../coco/types.py)。补充启动器分组、[工作台元数据](../../citynav/studio/methods.py)和确定性适配器测试，再用[报告命令](evaluation.md)验证单进程与多进程结果。
