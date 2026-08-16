#!/usr/bin/env python3
"""Check that both README variants expose the same public capability sections."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

EN_HEADINGS = (
    "## 20-second quickstart",
    "## What you get",
    "## Core workflow",
    "## Codex Skill",
    "## CLI",
    "## Scope and boundaries",
    "## Trust, claims, and privacy",
    "## Architecture",
    "## Development",
    "## License",
)
ZH_HEADINGS = (
    "## 20 秒快速开始",
    "## 你会得到什么",
    "## 核心工作流",
    "## Codex Skill",
    "## CLI",
    "## 范围与边界",
    "## 信任、声明与隐私",
    "## 架构",
    "## 开发",
    "## 许可证",
)
SHARED_TOKENS = (
    "lhf demo",
    "lhf validate",
    "lhf install-skill",
    "workspace-write",
    "CLAIM_POLICY.md",
    "SECURITY.md",
)


def main() -> int:
    english = (ROOT / "README.md").read_text(encoding="utf-8")
    chinese = (ROOT / "README.zh-CN.md").read_text(encoding="utf-8")
    errors: list[str] = []
    errors.extend(
        f"README.md missing {heading}" for heading in EN_HEADINGS if heading not in english
    )
    errors.extend(
        f"README.zh-CN.md missing {heading}" for heading in ZH_HEADINGS if heading not in chinese
    )
    for token in SHARED_TOKENS:
        if token not in english or token not in chinese:
            errors.append(f"bilingual token missing: {token}")
    if errors:
        print("\n".join(errors))
        return 1
    print("README bilingual capability parity passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
