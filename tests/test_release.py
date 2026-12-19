"""Integration contracts shared by the CLI, registries and reporting pipeline."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import numpy as np
import pytest

from baselines.catalog import COAP_METHODS, METHOD_DEFAULTS
from baselines.runner import write_json
from coco import COAP_NAME, CodeOnlyPolicyAgent, SkillRegistry
from coco.cli import main
from coco.evolution import evolution_loop
from coco.skills.registry import DEFAULT_REGISTRY_PATH
from evaluation.benchmark_metrics import build_full_report, load_records_from_path
from evaluation.orchestrator import select_episodes


def test_one_release_registry_and_skill_sources(tmp_path):
    raw = DEFAULT_REGISTRY_PATH.read_bytes()
    data = json.loads(raw)
    assert set(data) == {"skills"}
    sources = {DEFAULT_REGISTRY_PATH.parent / item["source"] for item in data["skills"]}
    assert len(sources) == len(data["skills"]) == 34
    assert sources == set((DEFAULT_REGISTRY_PATH.parent / "library").rglob("*.py"))
    shipped = SkillRegistry()
    assert len(shipped.ordered_skills()) == len(sources)
    with pytest.raises(ValueError, match="read-only"):
        shipped.save()
    with pytest.raises(ValueError):
        SkillRegistry.workspace(DEFAULT_REGISTRY_PATH)
    copy = SkillRegistry.workspace(tmp_path / "local" / "registry.json")
    assert copy.summary() == shipped.summary()
    assert copy.content_sha256() == shipped.content_sha256()
    record = copy.snapshot_records()[0]
    record.priority = 120
    copy.register(record)
    reloaded = SkillRegistry(copy.registry_path)
    assert reloaded.get(record.name).priority == 120
    assert reloaded.content_sha256() == copy.content_sha256() != shipped.content_sha256()
    assert DEFAULT_REGISTRY_PATH.read_bytes() == raw


def test_package_version_is_independent_of_the_policy(capsys):
    project = Path(__file__).resolve().parents[1] / "pyproject.toml"
    metadata = tomllib.loads(project.read_text(encoding="utf-8"))["project"]
    with pytest.raises(SystemExit) as exit_status:
        main(["--version"])
    assert exit_status.value.code == 0
    assert capsys.readouterr().out.strip() == f"{metadata['name']} {metadata['version']}"


def test_catalog_and_cli(capsys):
    assert len(METHOD_DEFAULTS.keys() - COAP_METHODS) == 19
    assert COAP_METHODS == {"coap", "coap-headless"}
    with pytest.raises(ValueError, match="Unsupported"):
        CodeOnlyPolicyAgent(mode="unknown")
    main(["skills", "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert len(payload["skills"]) == 34
    assert set(payload) == {"skills"}
    assert all("version" not in row for row in payload["skills"])
    assert COAP_NAME == "CoCo"
    main(["methods"])
    methods = capsys.readouterr().out.splitlines()[1:]
    assert {row.split()[0] for row in methods} == METHOD_DEFAULTS.keys()


def test_experiment_workspace_rejects_cross_split_ids(tmp_path):
    engine = evolution_loop.SkillEvolutionEngine(out_dir=tmp_path)
    test = select_episodes("test", "", 1, "all")[0]["id"]
    val = select_episodes("validation", "", 1, "all")[0]["id"]
    with pytest.raises(ValueError, match="train"):
        engine.run(iterations=1, train_episodes=[test], val_episodes=[val])


def test_failed_validation_preserves_workspace(monkeypatch, tmp_path):
    engine = evolution_loop.SkillEvolutionEngine(out_dir=tmp_path)
    workspace = engine.registry.registry_path
    before = workspace.read_bytes()
    candidate = engine.registry.snapshot_records()[0]
    candidate.priority += 1
    summary = {
        "success_rate": 0.2,
        "mean_score": 60.0,
        "mean_spl": 0.2,
        "mean_personal_space_ps": 0.0,
        "mean_group_intrusions": 0.0,
    }
    calls = []

    def evaluate(*args, **kwargs):
        path = Path(kwargs["registry_path"])
        calls.append(path)
        if path != workspace:
            assert path.read_bytes() != before
            assert workspace.read_bytes() == before
            raise RuntimeError("validation worker exited")
        return [], summary

    monkeypatch.setattr(evolution_loop, "run_episodes_batch", evaluate)
    monkeypatch.setattr(evolution_loop, "build_failure_report", lambda *a, **kw: {"failure_clusters": []})
    monkeypatch.setattr(engine.architect, "propose_skill_patch", lambda *a, **kw: (candidate, "test patch"))
    with pytest.raises(RuntimeError, match="validation worker"):
        engine.run(iterations=1)
    assert len(calls) == 3
    assert not calls[-1].exists()
    assert workspace.read_bytes() == before


@pytest.mark.parametrize(
    "flag,value", [("--limit", "-1"), ("--workers", "0"), ("--ticks", "-1"), ("--track", "x")]
)
def test_invalid_options_fail_before_writing(tmp_path, flag, value):
    out = tmp_path / "run"
    with pytest.raises(SystemExit) as raised:
        main(["evaluate", "--method", "pure-pursuit", flag, value, "--output", str(out)])
    assert raised.value.code == 2
    assert not out.exists()


def test_id_selection_is_unambiguous():
    task = select_episodes("test", "", 1, "native")[0]["id"]
    for split, selection in (("validation", task), ("test", f"{task},{task}"), ("test", "missing")):
        with pytest.raises(ValueError):
            select_episodes(split, selection, 0, "all")


def test_planner_number_serialization(tmp_path):
    log = tmp_path / "result.json"
    write_json(log, {"point": np.asarray([1.0, 2.0]), "speed": np.float32(0.5)})
    assert json.loads(log.read_text()) == {"point": [1, 2], "speed": 0.5}
    with pytest.raises(ValueError):
        write_json(log, {"speed": np.float32(np.nan)})


def test_cli_evaluation_and_resume(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("COAP_DISABLE_OPENVOCAB", "1")
    out = tmp_path / "coap-headless"
    args = [
        "evaluate",
        "--method",
        out.name,
        "--split",
        "validation",
        "--max-steps",
        "2",
        "--record-trace",
        "--output",
        str(out),
        "--limit",
        "1",
    ]
    main(args)
    result = next(out.glob("*/result.json"))
    mtime = result.stat().st_mtime_ns
    main(args)
    assert "already complete" in capsys.readouterr().out
    assert result.stat().st_mtime_ns == mtime
    report = tmp_path / "report"
    main(["report", "--inputs", str(out), "--out-dir", str(report)])
    assert (
        json.loads((report / "benchmark_summary.json").read_text())["methods"][out.name]["overall"]["n"] == 1
    )
    records = load_records_from_path(out)[out.name]
    with pytest.raises(ValueError, match="Duplicate"):
        build_full_report({out.name: records + records})
    with pytest.raises(SystemExit):
        main([*args[:-1], "2"])
    assert "episode_ids" in capsys.readouterr().err
    result.write_text("{}")
    with pytest.raises(SystemExit):
        main(args)
    assert "checksum mismatch" in capsys.readouterr().err


def test_report_refuses_empty_inputs(tmp_path):
    with pytest.raises(SystemExit):
        main(["report", "--inputs", str(tmp_path), "--out-dir", str(tmp_path / "empty")])
    assert not (tmp_path / "empty").exists()
