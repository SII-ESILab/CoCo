[Home](../../README.md) · [Guides](index.md) · [简体中文](../zh-CN/architecture.md)

# CoCo policy architecture

CoCo uses Code-Only-as-Policy (CoaP). A skill is a short Python function that can inspect the current state and change motion parameters. A single controller converts the combined parameters into an action. A language model can propose changes offline. Online execution needs the reviewed library and the appropriate sensors.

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

## One control step

1. [CityNavPhysicalAdapter](../../coco/adapters/citynav_adapter.py) produces a [RawSensorBundle](../../coco/types.py). Guidance and the selected sensor suite determine what the controller sees. Scoring events stay outside the skill interface.
2. [PerceptionPipeline](../../coco/perception/pipeline.py) estimates ego motion, local road geometry, moving agents, groups, signals and available gaps. Camera models can contribute detections and traversability.
3. [CodeOnlyPolicyAgent](../../coco/harness/policy_engine.py) runs enabled skills in ascending `(priority, name)` order. They share a [SkillApiContext](../../coco/harness/api_primitives.py). A later skill sees the parameters produced by earlier ones. `fired_skills` lists every activation and `active_skill` identifies the last active skill.
4. [The local planner](../../coco/field/trajectory_lattice.py) evaluates smooth candidate arcs over a receding horizon. [SafetyShield](../../coco/harness/safety_shield.py) filters the selected command before execution. The next cycle receives the executed command, including any brake override.

For example, route following can set a cruise speed, a passing skill can shift the lateral target, and the crosswalk rule can still request a stop. Inspect the full activation list when explaining a decision.

## Python API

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

Call `reset` on both sides for each new task. Use the manifest seed when reproducing a benchmark episode. [The runnable example](../../examples/first_episode.py) shows a full loop. For a new simulator, adapt sensor coordinates, clock, range units, route and control limits at the boundary. [ABotN's adapter](../../abotn_bench/agents/coap_agent.py) shows how to reuse the library.

## Editable registries and offline improvement

The [release registry](../../coco/skills/registry.json) points to one file per skill. The loader checks source paths, unique names and Python syntax. Create a writable copy for local work.

```python
from pathlib import Path
from coco import SkillRegistry

registry = SkillRegistry.workspace(Path(".eden/workspace/registry.json"))
print(len(registry.ordered_skills()))
```

A skill defines `apply_skill(api)`, reads the documented primitives, calls `api.set_field_params(...)` when applicable and returns a Boolean. See [the library index](skills.md). The [AST checks](../../coco/harness/sandbox.py) restrict syntax and builtins. A time check runs after the function returns. Review executable code before use and isolate untrusted proposals outside the process.

With a trusted OpenAI-compatible local service, run the optional [offline loop](../../coco/evolution/evolution_loop.py).

```bash
python scripts/evolve_skills.py --iterations 1 --vlm-url http://127.0.0.1:8000/v1 \
  --vlm-model coap-architect --out-dir .eden/workspace/improvement
```

A training failure report informs a candidate patch. A temporary registry runs on the same validation tasks as the incumbent. [The configuration](../../coco/config/evolution.yaml) sets the minimum gain and allowed regressions. Only accepted changes reach the writable registry. Keep test tasks separate throughout.
