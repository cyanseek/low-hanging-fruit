from __future__ import annotations

from low_hanging_fruit.models import WorkMode
from low_hanging_fruit.prompt_builder import build_prompt, infer_language, infer_modes


def test_language_and_mode_inference() -> None:
    assert infer_language("请验证这个猜想，并寻找第二种解法") == "zh-CN"
    modes = infer_modes("Please verify this proof and find a second solution")
    assert WorkMode.VERIFY in modes
    assert WorkMode.REPLAY in modes


def test_prompt_prevents_recursive_execution() -> None:
    prompt = build_prompt("find an opportunity", "run-directory", "en", [WorkMode.DISCOVER])
    assert "Do not launch lhf or Codex recursively" in prompt
    assert "Return only one JSON object" in prompt
