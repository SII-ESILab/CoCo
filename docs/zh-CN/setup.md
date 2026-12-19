[首页](../../README.zh-CN.md) · [文档目录](index.md) · [English](../en/setup.md)

# 安装与运行目录

| 目标 | 本地依赖 |
| --- | --- |
| 策略、CPU 仿真和测试 | Python 3.11–3.12、Node.js ≥20、Git，启动脚本使用 Bash |
| 独立驾驶页 | Python 构建页面，支持 WebGL 2 的浏览器驾驶 |
| GPU 环境 | Linux x86-64、兼容 CUDA 12.8 的 NVIDIA 驱动、`uv`、`curl`、Git LFS 和 C++ 编译工具 |
| CityNav RGB-D | GPU 环境、Vulkan、CARLA 1.0 和含配套 .NET 工具的 UE 5.9 Linux 编辑器 |
| ABotN 三维高斯 | GPU 环境、含 `nvcc` 的匹配 CUDA 工具链、官方场景与评测器 |

## CPU 安装

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
node --version
coco doctor
python examples/gymnasium_loop.py
```

通过 wheel 安装时，在可写目录运行 `coco doctor`。wheel 内含 Python API、仿真工作进程、任务清单、控制器与界面文件。原生渲染源码、素材处理工具和 Bash 启动器位于源码仓库。

## 公共 GPU 环境

建议在本地高速磁盘上使用独立的可写目录。省略下面的环境变量时，默认使用项目内的 `.eden/`。安装、启动和工作进程应共用这一配置。

```bash
export CITYNAV_EDEN_ROOT="$HOME/.cache/coco-nav"
bash tools/eden/prepare.sh env
bash tools/social/prepare.sh
bash scripts/setup_vision.sh
```

环境脚本按[渲染依赖清单](../../citynav/render/requirements.lock)安装独立的 Python 3.12。后两个脚本补充 Gymnasium，下载固定版本的 Grounding DINO Tiny 和 Mask2Former。明确传入 `env` 只安装 Eden 运行环境。ABotN 用户可以直接转到[三维高斯评测](abotn.md)。

## CityNav 相机服务

通过有权使用的渠道准备 UE 5.9 编辑器。`CITYNAV_UE_ROOT` 指向含 `Engine/` 的目录。CARLA 安装器读取[固定来源清单](../../assets/visual/native-city/sources.json)，Town_C 需要 AdditionalMaps。

```bash
git lfs pull
git lfs fsck
export CITYNAV_UE_ROOT=/path/to/UE_5.9
bash tools/visual/prepare-native-city.sh --additional-maps
bash tools/visual/prepare-ue.sh
bash scripts/studio_ctl.sh start render
curl -fsS http://127.0.0.1:8771/eden/health
bash scripts/studio_ctl.sh stop render
```

[八卡启动器](../../scripts/run_citynav_8gpu.sh)会创建自己的渲染服务。需复用同一块卡时，先停止交互渲染器。首次运行的时间主要可能花在加载模型、编译着色器和读取地图上。

## 存储与排查

| 运行目录下的路径 | 内容 |
| --- | --- |
| `python/`、`site-packages/`、`social/python/` | 托管解释器与依赖 |
| `cache/`、`baselines/` | 模型缓存、上游仓库、权重与可选依赖 |
| `carla/`、`unreal/`、`junction/` | 地图、UE 工程、编译模块与 OpenUSD |
| `abotn_bench/` | 评测器、CUDA 扩展和场景链接 |
| `run/`、`results/` | 服务日志、进程记录、逐任务输出与报告 |

直接调用 GPU 环境时，建议在子 shell 中运行，避免缓存目录和模块路径影响其他命令。

```bash
(
  source tools/eden/env.sh
  export PYTHONPATH="$CITYNAV_EDEN_ROOT/social/python:$PYTHONPATH"
  "$EDEN_PY" -m coco doctor
)
```

网格无法打开时，先检查 `git lfs ls-files` 和 `git lfs pull`。原生渲染失败时，检查引擎路径、CARLA 安装目录、Vulkan 设备及 `bash scripts/studio_ctl.sh logs render`。先跑通单卡单进程，再增加并发。
