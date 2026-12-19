[首页](../../README.zh-CN.md) · [文档目录](index.md) · [English](../en/architecture.md)

# CoCo 策略架构

CoCo 使用 Code-Only-as-Policy（CoaP）架构。每项技能都是一个简短的 Python 函数，读取当前状态并调整运动参数。统一的控制器把组合后的参数转换为动作。语言模型可以离线提出修改，在线运行只需要已审阅的技能库和对应传感器。

```mermaid
flowchart LR
  A[CityNav / ABotN] --> B[Sensor adapter]
  B --> C[Perception]
  C --> D[Ordered skills]
  D --> E[Trajectory lattice]
  E --> F[Safety filter]
  F --> A
  G[Offline validation] -.-> D
```

## 一次控制周期

1. [CityNavPhysicalAdapter](../../coco/adapters/citynav_adapter.py)构造 [RawSensorBundle](../../coco/types.py)。引导协议和传感器组合决定策略输入，技能接口不提供评分事件。
2. [PerceptionPipeline](../../coco/perception/pipeline.py)估计自车运动、局部道路、动态目标、群体、信号与可行间隙。相机模型还可提供视觉检测和可通行性信息。
3. [CodeOnlyPolicyAgent](../../coco/harness/policy_engine.py)按 `(priority, name)` 升序调用启用的技能。所有技能共享 [SkillApiContext](../../coco/harness/api_primitives.py)，后执行的技能能看到前序修改。`fired_skills` 给出全部触发记录，`active_skill` 标记最后触发的技能。
4. [局部规划器](../../coco/field/trajectory_lattice.py)在滚动时域内评估平滑候选弧线。[SafetyShield](../../coco/harness/safety_shield.py)在执行前过滤选中的控制指令。实际执行的动作和制动干预会反馈给下一个周期。

例如，巡航技能先设置速度，避让技能再调整横向目标，最后横道规则仍能要求停车。解释一次决策时，应结合完整触发记录。

## Python 接口

```python
from coco import CodeOnlyPolicyAgent
from coco.adapters.citynav_adapter import CityNavPhysicalAdapter

agent = CodeOnlyPolicyAgent()
with CityNavPhysicalAdapter(episode="campus-07-s15", ticks=2) as sim:
    obs, info = sim.reset(seed=42)
    agent.reset(seed=42)
    action = agent.act(obs)
    print(agent.telemetry()["policy"]["fired_skills"])
    obs, reward, terminated, truncated, info = sim.step(action.throttle, action.turn, action.brake)
```

每个任务开始时分别重置环境和策略。复现基准任务时使用清单中的随机种子。[运行示例](../../examples/first_episode.py)给出了循环过程。接入新仿真器时，在适配层统一传感器坐标、时钟、量程单位、路线与动作约束。[ABotN 适配器](../../abotn_bench/agents/coap_agent.py)展示了如何复用技能库。

## 可编辑技能库与离线改进

[发布版注册表](../../coco/skills/registry.json)为每项技能指定独立源文件。加载器检查文件路径、名称唯一性和 Python 语法。需要本地修改时创建可写副本。

```python
from pathlib import Path
from coco import SkillRegistry

registry = SkillRegistry.workspace(Path(".eden/workspace/registry.json"))
print(len(registry.ordered_skills()))
```

技能实现 `apply_skill(api)`，读取接口状态，按需调用 `api.set_field_params(...)`，返回布尔值。具体示例见[技能索引](skills.md)。[AST 检查](../../coco/harness/sandbox.py)限制语法和内置函数，耗时检查发生在函数返回后。运行前应审阅代码，来源不可信的提案需要在进程外隔离。

准备好可信的本地 OpenAI 兼容服务后，可运行可选的[离线改进循环](../../coco/evolution/evolution_loop.py)。

```bash
python scripts/evolve_skills.py --iterations 1 --vlm-url http://127.0.0.1:8000/v1 \
  --vlm-model coap-architect --out-dir .eden/workspace/improvement
```

训练失败报告用于提出候选修改。候选库写入临时目录，与当前策略在相同验证任务上比较。[配置文件](../../coco/config/evolution.yaml)指定最小收益和允许的退化数量。只有通过验证的修改会写入工作副本，全程保留测试集用于最终评测。
