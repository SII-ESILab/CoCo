"""Load the shipped policy or an isolated, editable workspace."""

from __future__ import annotations

import json
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any, Callable

from coco.harness.api_primitives import SkillApiContext
from coco.harness.sandbox import AstSandbox
from coco.skills.base import SkillRecord

DEFAULT_REGISTRY_PATH = Path(__file__).with_name("registry.json").resolve()
LIBRARY = DEFAULT_REGISTRY_PATH.parent / "library"


class SkillRegistry:
    """Compile and order trusted skills. User changes live outside the package."""

    def __init__(self, registry_path: Path | str | None = None, sandbox: AstSandbox | None = None) -> None:
        self.registry_path = Path(registry_path).resolve() if registry_path else DEFAULT_REGISTRY_PATH
        self.sandbox = sandbox or AstSandbox()
        self._skills: dict[str, SkillRecord] = {}
        self._compiled: dict[str, Callable[[SkillApiContext], bool]] = {}
        data = json.loads(self.registry_path.read_text(encoding="utf-8"))
        self.evolution_history = list(data.get("history", []))
        shipped = self.registry_path == DEFAULT_REGISTRY_PATH
        for item in data["skills"]:
            if shipped:
                path = (DEFAULT_REGISTRY_PATH.parent / item["source"]).resolve()
                if not path.is_relative_to(LIBRARY) or path.suffix != ".py":
                    raise ValueError(f"Invalid skill source {path}")
                item = dict(item, source_code=path.read_text(encoding="utf-8"), origin="release")
            record = SkillRecord.from_dict(item)
            if not record.name or record.name in self._skills:
                raise ValueError(f"Missing or duplicate skill name {record.name!r}")
            self.register(record, save=False)
        if not self.ordered_skills():
            raise ValueError("A policy requires at least one enabled skill")

    @classmethod
    def workspace(cls, path: Path | str) -> SkillRegistry:
        """Create a private snapshot on first use. Never write into the release."""
        dest = Path(path).resolve()
        if dest == DEFAULT_REGISTRY_PATH or dest.is_relative_to(LIBRARY):
            raise ValueError("Choose a workspace outside the packaged skill library")
        if dest.exists():
            return cls(dest)
        registry = cls()
        registry.registry_path = dest
        registry.save()
        return registry

    def register(self, record: SkillRecord, *, save: bool = True) -> None:
        if save and self.registry_path == DEFAULT_REGISTRY_PATH:
            raise ValueError("Use SkillRegistry.workspace(path) to edit skills")
        if not record.name:
            raise ValueError("A skill must have a name")
        fn = self.sandbox.compile_skill(record.source_code)
        self._skills[record.name] = record
        self._compiled[record.name] = fn
        if save:
            self.save()

    def get(self, name: str) -> SkillRecord | None:
        return self._skills.get(name)

    def ordered_skills(self) -> list[tuple[SkillRecord, Callable[[SkillApiContext], bool]]]:
        return [(rec, self._compiled[rec.name]) for rec in self._ordered() if rec.enabled]

    def _ordered(self) -> list[SkillRecord]:
        return sorted(self._skills.values(), key=lambda r: (r.priority, r.name))

    def snapshot_records(self) -> list[SkillRecord]:
        return [SkillRecord.from_dict(r.to_dict()) for r in self._ordered()]

    def restore_records(self, records: list[SkillRecord], *, save: bool = True) -> None:
        self._skills.clear()
        self._compiled.clear()
        for record in records:
            self.register(record, save=False)
        if save:
            self.save()

    def save(self) -> None:
        if self.registry_path == DEFAULT_REGISTRY_PATH:
            raise ValueError("The packaged registry is read-only")
        payload = {
            "skills": [r.to_dict() for r in self._ordered()],
            "history": self.evolution_history,
        }
        parent = self.registry_path.parent
        parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
        with NamedTemporaryFile("w", encoding="utf-8", dir=parent, delete=False) as handle:
            handle.write(text)
        Path(handle.name).replace(self.registry_path)

    def content_sha256(self) -> str:
        """Identify the ordered skill definitions independently of the workspace and edit log."""
        content = json.dumps(self.summary(), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return sha256(content.encode("utf-8")).hexdigest()

    def summary(self) -> list[dict[str, Any]]:
        return [record.to_dict() for record in self._ordered()]
