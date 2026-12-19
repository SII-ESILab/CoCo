"""Run a short closed loop on CPU, with a reproducible CityNav task and seed."""

from coco import CodeOnlyPolicyAgent
from coco.adapters.citynav_adapter import CityNavPhysicalAdapter
from evaluation.orchestrator import select_episodes


def main() -> None:
    task = select_episodes("validation", "", 1, "synthetic")[0]
    agent = CodeOnlyPolicyAgent()
    agent.perception.vision_skill.enabled = False
    print(f"Episode {task['id']} | {task['evalTrack']} | seed {task['seed']}")
    with CityNavPhysicalAdapter(episode=task["id"], ticks=2) as env:
        obs, _ = env.reset(seed=task["seed"])
        agent.reset(seed=task["seed"])
        for _ in range(20):
            command = agent.act(obs)
            fired = agent.telemetry()["policy"]["fired_skills"]
            print(
                f"{obs.sim_time:5.2f}s  throttle={command.throttle:+.2f}  turn={command.turn:+.2f}  "
                f"brake={command.brake}  skills={', '.join(fired)}"
            )
            obs, _, terminated, truncated, info = env.step(command.throttle, command.turn, command.brake)
            if terminated or truncated:
                print(f"Episode ended with status {info['status']}")
                break


if __name__ == "__main__":
    main()
