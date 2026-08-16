"""Human-readable difficulty labels."""

DIFFICULTY_LABELS_EN = {1: "very low", 2: "low", 3: "moderate", 4: "high", 5: "very high"}
DIFFICULTY_LABELS_ZH = {1: "很低", 2: "低", 3: "中等", 4: "高", 5: "很高"}


def difficulty_label(value: int, language: str = "en") -> str:
    if value not in DIFFICULTY_LABELS_EN:
        raise ValueError("difficulty must be between 1 and 5")
    return (
        DIFFICULTY_LABELS_ZH[value]
        if language.lower().startswith("zh")
        else DIFFICULTY_LABELS_EN[value]
    )
