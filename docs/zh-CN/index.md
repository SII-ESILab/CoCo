[首页](../../README.zh-CN.md) · [文档目录](index.md) · [English](../en/index.md)

# CoCo 使用指南

从 [CPU 快速开始](../../README.zh-CN.md)观察策略如何控制机器人，再根据需求选择下面的路径。除非文档另有说明，命令均在仓库根目录执行。

| 目标 | 先读 | 再实践 |
| --- | --- | --- |
| 运行仿真器 | [环境配置](setup.md) | [CityNav 任务、传感器与 Gymnasium](citynav.md) |
| 理解一次决策 | [在线策略架构](architecture.md) | [34 项技能](skills.md)和[交互工作台](studio.md) |
| 比较不同方法 | [基线适配器](baselines.md) | [CityNav 评测与指标](evaluation.md) |
| 测试真实采集场景 | [GPU 运行环境](setup.md) | [ABotN-Bench](abotn.md) |
| 修改模块 | [贡献指南](../../CONTRIBUTING.zh-CN.md) | [测试](../../tests/)和[示例](../../examples/) |

## 常用命令

```bash
coco --help
coco doctor
coco methods
coco skills
coco evaluate --help
coco report --help
```

也可以通过 `python -m coco` 调用相同的命令。`coco --version` 可查看 Python 包的发行版本。外部资源和署名见[第三方声明](../../THIRD_PARTY.zh-CN.md)。
