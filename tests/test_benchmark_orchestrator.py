"""Regression checks for resumable policies and rendered CityNav work queues."""

import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from abotn_bench.batch import show_progress
from evaluation.orchestrator import partition_rendered_work
from evaluation.protocol import policy_fingerprint, policy_sources


class BenchmarkOrchestratorTests(unittest.TestCase):
    def test_native_map_loading_and_no_lost_tasks(self):
        native = [
            {"id": i, "sceneId": "large" if i < 8 else "small", "backend": "native", "maxSeconds": 10}
            for i in range(10)
        ]
        ue = [{"id": 10 + i, "backend": "synthetic", "maxSeconds": 5} for i in range(4)]
        shards, queue = partition_rendered_work(native + ue, 4)
        self.assertEqual(queue, ue)
        self.assertEqual(sorted(len(s) for s in shards), [0, 2, 4, 4])
        self.assertTrue(all(len({e["sceneId"] for e in s}) <= 1 for s in shards))
        # Also cover resumes, when one backend or a small subset remains.
        for sample in (native + ue, native, ue, native[:2] + ue[:1], native[:1]):
            for n in range(1, len(sample) + 2):
                shards, queue = partition_rendered_work(sample, n)
                self.assertEqual(len(shards), min(n, len(sample)))
                self.assertCountEqual(
                    [e["id"] for s in shards + [queue] for e in s], [e["id"] for e in sample]
                )
                if len(shards) == 1:
                    self.assertFalse(queue)
                if not queue:
                    self.assertTrue(all(shards))

    def test_budget_takes_priority_over_episode_count(self):
        eps = [{"sceneId": "long", "backend": "native", "maxSeconds": seconds} for seconds in [1, 1, 1, 3]]
        shards, queue = partition_rendered_work(eps, 2)
        self.assertFalse(queue)
        self.assertEqual([sum(e["maxSeconds"] for e in s) for s in shards], [3, 3])

    def test_runtime_hash_tracks_policy_including_config_and_skills(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = root / "coco"
            package.mkdir()
            inputs = [package / p for p in ("control.py", "config.yaml", "registry.json")]
            for p in inputs:
                p.write_text("original")
            original = policy_fingerprint(root, policy_sources(root))
            for p in inputs:
                p.write_text("updated")
                self.assertNotEqual(policy_fingerprint(root, policy_sources(root)), original)
                p.write_text("original")
            (root / "report.py").write_text("report")
            self.assertEqual(policy_fingerprint(root, policy_sources(root)), original)

    def test_abotn_progress_ignores_partial_or_unrelated_results(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            folder = base / "indoor" / "hall"
            row = {"episode_id": "hall", "task_id": "a", "status": "stop", "metrics": {"success": False}}
            files = {
                "a": json.dumps(row),
                "b": "{",
                "c": json.dumps(row),
                "d": json.dumps(dict(row, task_id="d", status="running")),
                "extra": json.dumps(dict(row, task_id="extra")),
            }
            for key, raw in files.items():
                (folder / key).mkdir(parents=True)
                (folder / key / "result.json").write_text(raw)
            output = StringIO()
            with redirect_stdout(output):
                show_progress(base, [("indoor", "hall", ("a", "b", "c", "d", "e"))])
            self.assertIn("1/5 tasks  0/1 scenes", output.getvalue())
            self.assertIn("4 pending", output.getvalue())
            self.assertEqual({f.parent.name: f.read_text() for f in base.rglob("result.json")}, files)
            self.assertFalse((base / "_logs").exists())
