"""Template registry for testclaw."""

from __future__ import annotations

import json
from pathlib import Path

from nanobot.testclaw.state import ScenarioSpec
from nanobot.utils.helpers import ensure_dir


BUILTIN_SCENARIOS: dict[str, ScenarioSpec] = {
    "baseline": ScenarioSpec(
        name="baseline",
        description="Minimal smoke test for clean-session message handling.",
        instructions=(
            "You are being tested inside testclaw. Answer the user request directly, keep "
            "responses concise, and do not assume hidden state beyond the current session."
        ),
        active_skills=[],
        source="builtin",
    ),
    "skills-demo": ScenarioSpec(
        name="skills-demo",
        description="Template that explicitly loads a built-in skill into the context.",
        instructions=(
            "Prefer using the loaded skill when it is relevant. If the skill is not needed, "
            "answer normally and do not invent tool usage."
        ),
        active_skills=["summarize"],
        source="builtin",
    ),
}


class ScenarioRegistry:
    """Load built-in and workspace templates."""

    def __init__(self, base_workspace: Path):
        self.base_workspace = base_workspace
        self.runtime_root = ensure_dir(base_workspace / "testclaw")
        self.scenarios_dir = ensure_dir(self.runtime_root / "scenarios")

    def list(self) -> list[ScenarioSpec]:
        merged = dict(BUILTIN_SCENARIOS)
        for path in sorted(self.scenarios_dir.glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            scenario = ScenarioSpec.from_dict(data | {"source": str(path)})
            merged[scenario.name] = scenario
        return sorted(merged.values(), key=lambda item: item.name)

    def names(self) -> list[str]:
        return [item.name for item in self.list()]

    def get(self, name: str) -> ScenarioSpec:
        for scenario in self.list():
            if scenario.name == name:
                return scenario
        raise KeyError(f"Unknown template: {name}")
