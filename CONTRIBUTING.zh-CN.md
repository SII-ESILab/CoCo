[English](CONTRIBUTING.md) · **简体中文**

# 参与 CoCo 开发

## 开发检查

按[安装指南](docs/zh-CN/setup.md)准备 CPU 环境。每个分支聚焦一项改动，模型下载、生成媒体、运行结果和可编辑技能副本保存在 Git 管理范围之外。

```bash
python -m pip install -e '.[dev]'
make check
make smoke
make web
make wheel
```

`make check` 运行格式检查、静态分析、Python 与 Node.js 测试、本地链接与双语示例检查，并重新生成任务清单进行比对。`make smoke` 验证两个 Python 接口和八卡调度计划。CI 还会在仓库外验证 wheel 安装。

## 修改范围与验证

- **策略** · 在训练或验证任务复现行为。针对接近速度、间隙等通用条件写测试。决策逻辑中不要使用任务 ID、场景名称或测试集标签。参照[技能接口](docs/zh-CN/architecture.md)，同步更新[注册表](coco/skills/registry.json)、测试与索引。
- **仿真器** · 用固定种子检查可重复性，说明物理、计分、任务分布或传感器可见性变化。设计发生变化时检查重新生成的清单并更新元数据。
- **方法与指标** · 添加最小样例、预期数值、观测需求和时钟假设，检查不同协议下的运行无法混合续跑。
- **素材** · 在[明细](assets/visual/NOTICE.md)中记录来源、转换方式与许可。大体积二进制文件用 Git LFS 管理。在完整检出中运行 `git lfs fsck`。
- **文档** · 同步维护两个语言版本，双语指南中的代码块应保持一致。

## 可选在线检查

先用默认端口启动相应的[工作台服务](docs/zh-CN/studio.md)。ABotN 的 Python 进程需要能够访问官方评测器和数据集。

```bash
COCO_LIVE_TESTS=1 python -m pytest -q tests/test_web_studio.py
COCO_ABOTN_LIVE_TESTS=1 python -m pytest -q tests/test_abotn_bench.py
```

同时设置 `COCO_VLLM_LIVE_TESTS=1` 和 `COCO_LIVE_TESTS=1` 可以额外检查语言模型服务。OpenUSD 测试需要 `pxr` 和完整素材。提交合并请求时说明所运行的命令、跳过的硬件测试和使用的输入。
