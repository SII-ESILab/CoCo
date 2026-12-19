"""CoCo — executable code skills for outdoor social navigation."""

from coco.types import (
    ActionCommand,
    EgoState,
    FieldParams,
    NavGoal,
    RawSensorBundle,
    RoadGeometry,
    SemanticFact,
    SocialGroupHull,
    TrackedAgent,
    TrafficLightState,
    WorldState,
)

COAP_NAME = "CoCo"

__all__ = [
    "CodeOnlyPolicyAgent",
    "SkillRegistry",
    "COAP_NAME",
    "ActionCommand",
    "EgoState",
    "FieldParams",
    "NavGoal",
    "RawSensorBundle",
    "RoadGeometry",
    "SemanticFact",
    "SocialGroupHull",
    "TrackedAgent",
    "TrafficLightState",
    "WorldState",
]


def __getattr__(name: str):
    """Load the controller on demand, keeping configuration and CLI imports lightweight."""
    if name == "CodeOnlyPolicyAgent":
        from coco.harness.policy_engine import CodeOnlyPolicyAgent

        return CodeOnlyPolicyAgent
    if name == "SkillRegistry":
        from coco.skills import SkillRegistry

        return SkillRegistry
    raise AttributeError(name)
