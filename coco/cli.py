"""Command-line entry point. Heavy optional dependencies load only for their commands."""

from __future__ import annotations

import argparse
import importlib
import json
import shutil
import subprocess
import sys
from collections import Counter
from importlib import metadata

from coco import COAP_NAME
from coco.runtime import ROOT

COMMANDS = {
    "evaluate": ("evaluation.orchestrator", "Run a CityNav policy or baseline"),
    "report": ("evaluation.benchmark_metrics", "Score CityNav runs and export JSON, Markdown and LaTeX"),
    "studio": ("citynav.studio.server", "Serve CityNav Studio"),
    "datasets": ("abotn_bench.datasets", "Validate and index ABotN scenes"),
    "abotn": ("abotn_bench.batch", "Evaluate CoCo on ABotN-Bench"),
    "abotn-studio": ("abotn_bench.web.server", "Serve ABotN Studio"),
}


def package_version() -> str:
    """Read the distribution metadata, including when run from an unpacked source tree."""
    try:
        return metadata.version("coco-nav")
    except metadata.PackageNotFoundError:
        import tomllib

        return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]


def doctor() -> None:
    """Fail early on corrupt resources, missing Node or a broken Python-to-JS bridge."""
    from coco import CodeOnlyPolicyAgent
    from coco.adapters.citynav_adapter import CityNavPhysicalAdapter

    node = shutil.which("node")
    if node is None:
        raise SystemExit("Missing Node.js. Install Node.js 20 or newer.")
    version = subprocess.check_output([node, "--version"], text=True).strip()
    if int(version.lstrip("v").split(".")[0]) < 20:
        raise SystemExit(f"Node.js {version} is too old. Install Node.js 20 or newer.")
    catalog = json.loads((ROOT / "citynav/benchmark/episodes.json").read_text(encoding="utf-8"))
    episodes = catalog["episodes"]
    splits = Counter(row["split"] for row in episodes)
    if splits != {"train": 2000, "validation": 300, "test": 500} or len({e["id"] for e in episodes}) != 2800:
        raise SystemExit("Unexpected CityNav task catalog")
    agent = CodeOnlyPolicyAgent()
    count = len(agent.registry.ordered_skills())
    if count != 34:
        raise SystemExit(f"Expected 34 skills, found {count}")
    episode = next(e for e in episodes if e["split"] == "validation")
    with CityNavPhysicalAdapter(episode=episode["id"], ticks=2) as env:
        obs, _ = env.reset(seed=episode["seed"])
        agent.reset(seed=episode["seed"])
        action = agent.act(obs)
        next_obs, *_ = env.step(action.throttle, action.turn, action.brake)
        if next_obs.sim_time <= obs.sim_time:
            raise SystemExit("The CityNav clock did not advance")
    print(f"{COAP_NAME} | Python {sys.version.split()[0]} | Node.js {version}")
    print(f"{count} skills | {len(episodes)} episodes | {dict(splits)}")
    print(f"CityNav headless step OK | {episode['id']} | {next_obs.sim_time:.2f} s")


def main(argv: list[str] | None = None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(prog="coco", description="CoCo · Code of Conduct")
    parser.add_argument("--version", action="version", version=f"coco-nav {package_version()}")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="Validate installation, skills, task manifest and a simulation step")
    skills = commands.add_parser("skills", help="Inspect the released skill library")
    skills.add_argument("--json", action="store_true", help="Include executable source and metadata")
    commands.add_parser("methods", help="List evaluation methods and input requirements")
    for key, (_, description) in COMMANDS.items():
        commands.add_parser(key, help=description, add_help=False)
    if argv and argv[0] in COMMANDS:
        try:
            module = importlib.import_module(COMMANDS[argv[0]][0])
        except ModuleNotFoundError as exc:
            if exc.name and exc.name.split(".")[0] == "abotn_evaluator":
                parser.error("Prepare the ABotN evaluator with bash scripts/setup_abotn.sh")
            raise
        module.main(argv[1:])
        return
    args = parser.parse_args(argv)
    if args.command == "doctor":
        doctor()
    elif args.command == "skills":
        from coco.skills import SkillRegistry

        registry = SkillRegistry()
        if args.json:
            print(json.dumps({"skills": registry.summary()}, ensure_ascii=False))
        else:
            for skill, _ in registry.ordered_skills():
                print(f"{skill.priority:3}  {skill.category:10}  {skill.name}")
    elif args.command == "methods":
        from baselines.catalog import METHOD_DEFAULTS, VLM_METHODS

        print("Method             Track     Ticks   Camera   LLM/VLM")
        for name, row in METHOD_DEFAULTS.items():
            print(
                f"{name:18} {row['default_track']:9} {row['ticks']:<7} "
                f"{'yes' if row['needs_render'] else 'no':8} {'yes' if name in VLM_METHODS else 'no'}"
            )
