from __future__ import annotations

import json
from pathlib import Path


def test_plugin_manifest_points_to_local_skill_and_mcp(project_root: Path) -> None:
    manifest = json.loads(
        (project_root / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8")
    )
    assert manifest["version"] == "0.2.0"
    assert manifest["skills"] == "./skills/"
    assert (project_root / "skills" / "low-hanging-fruit" / "SKILL.md").is_file()
    assert manifest["mcpServers"] == "./.mcp.json"
    mcp = json.loads((project_root / ".mcp.json").read_text(encoding="utf-8"))
    server = mcp["mcpServers"]["low-hanging-fruit"]
    assert server["command"] == "uv"
    assert "lhf-mcp" in server["args"]
