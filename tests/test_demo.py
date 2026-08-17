from __future__ import annotations

import json
import shutil
from pathlib import Path

from low_hanging_fruit.verification.schema import SchemaVerifier


def test_offline_demo_is_complete_and_valid(demo_bundle: Path) -> None:
    result = SchemaVerifier().validate(demo_bundle)
    assert result.valid, result.errors
    expected = {
        "report.md",
        "report.html",
        "opportunities.json",
        "sources.json",
        "source-snapshots.json",
        "campaign.zh-CN.md",
        "campaign.en.md",
        "pilot.md",
        "verification-plan.md",
        "verification-records.json",
        "agent-output.json",
        "codex-last-message.md",
        "codex-stderr.log",
        "golden-eval.json",
        "run-manifest.json",
    }
    assert expected <= {path.name for path in demo_bundle.iterdir()}
    records = json.loads((demo_bundle / "verification-records.json").read_text(encoding="utf-8"))
    assert {record["status"] for record in records} == {
        "mechanically_verified",
        "rejected",
        "unverified",
        "sanity_checked",
    }
    reproduction = next(record["reproduction"] for record in records if record["reproduction"])
    assert reproduction["status"] == "recorded_not_executed"
    manifest = json.loads((demo_bundle / "run-manifest.json").read_text(encoding="utf-8"))
    assert "command-metadata.json" in manifest["artifact_files"]
    assert "codex-events.jsonl" in manifest["artifact_files"]
    assert "golden-eval.json" in manifest["artifact_files"]
    golden = json.loads((demo_bundle / "golden-eval.json").read_text(encoding="utf-8"))
    assert golden["passed"] is True
    assert golden["score"] == 100


def test_manifest_detects_artifact_tampering(demo_bundle: Path, tmp_path: Path) -> None:
    copied = tmp_path / "copied bundle"
    shutil.copytree(demo_bundle, copied)
    (copied / "report.md").write_text("tampered\n", encoding="utf-8")
    result = SchemaVerifier().validate(copied)
    assert not result.valid
    assert "hash mismatch: report.md" in result.errors


def test_manifest_cannot_hide_tampering_by_dropping_hash(demo_bundle: Path, tmp_path: Path) -> None:
    copied = tmp_path / "missing hash"
    shutil.copytree(demo_bundle, copied)
    manifest_path = copied / "run-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    del manifest["artifact_files"]["report.md"]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    result = SchemaVerifier().validate(copied)
    assert not result.valid
    assert "artifacts missing manifest hashes: report.md" in result.errors


def test_html_is_static_accessible_and_bilingual(demo_bundle: Path) -> None:
    html = (demo_bundle / "report.html").read_text(encoding="utf-8")
    assert '<meta name="viewport"' in html
    assert 'aria-label="score caveat"' in html
    assert "审计一个有限精确算术证书" in html
    assert "<script" not in html
