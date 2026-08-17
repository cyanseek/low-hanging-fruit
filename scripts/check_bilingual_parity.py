#!/usr/bin/env python3
"""Check that both README variants expose the same public capability sections."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

EN_HEADINGS = (
    "## 60-second quickstart",
    "## What problem does it solve?",
    "## One input: what happens next?",
    "## The complete run",
    "## What you get",
    "## Golden Standard: when is a run package acceptable?",
    "## Choose an entry point",
    "## Architecture",
    "## Trust, privacy, and safety boundaries",
    "## Scope and non-goals",
    "## Development and verification",
    "## License",
)
ZH_HEADINGS = (
    "## 60 秒快速开始",
    "## 它真正解决什么问题",
    "## 一句话输入，系统会做什么",
    "## 一次运行的完整链路",
    "## 你最终会得到什么",
    "## Golden Standard：怎样判断一份运行包合格",
    "## 四种使用入口如何选择",
    "## 架构",
    "## 信任、隐私与安全边界",
    "## 范围与非目标",
    "## 开发与验证",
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
