from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from low_hanging_fruit.mcp_server import (
    _managed_path,
    create_offline_demo,
    finalize_research_package,
    prepare_research_request,
)


def test_prepare_request_returns_prompt_and_modes() -> None:
    prepared = prepare_research_request("找一个可验证的数学问题")
    assert prepared["language"] == "zh-CN"
    assert "verify" in prepared["modes"]
    assert "Return only one JSON object" in prepared["prompt"]


def test_managed_path_rejects_escape(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("LHF_WORKSPACE_ROOT", str(tmp_path))
    try:
        _managed_path("../outside")
    except ValueError as error:
        assert "must stay within" in str(error)
    else:
        raise AssertionError("path escape was accepted")


def test_mcp_demo_core(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("LHF_WORKSPACE_ROOT", str(tmp_path))
    result = create_offline_demo("mcp-demo")
    assert result["valid"] is True
    assert result["golden_score"] == 100


def test_mcp_finalizer_runs_supplied_bounded_exact_checks(
    demo_bundle: Path, tmp_path: Path, monkeypatch
) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("LHF_WORKSPACE_ROOT", str(tmp_path))
    output = json.loads((demo_bundle / "agent-output.json").read_text(encoding="utf-8"))
    result = finalize_research_package(
        output,
        "finalized",
        [
            {
                "opportunity_id": "exact-odd-sum",
                "certificate_type": "sum_first_odds",
                "n": 10,
                "claimed_total": 100,
            },
            {
                "opportunity_id": "damaged-odd-sum",
                "certificate_type": "sum_first_odds",
                "n": 8,
                "claimed_total": 63,
            },
        ],
    )
    assert result["exact_certificates"] == 2
    assert result["golden_passed"] is True
    finalized = json.loads(
        (tmp_path / "finalized" / "agent-output.json").read_text(encoding="utf-8")
    )
    statuses = {item["id"]: item["current_status"] for item in finalized["opportunities"]}
    assert statuses["exact-odd-sum"] == "mechanically_verified"
    assert statuses["damaged-odd-sum"] == "rejected"


def test_stdio_mcp_lists_and_calls_tools(project_root: Path, tmp_path: Path) -> None:
    async def exercise() -> None:
        environment = os.environ.copy()
        environment["PYTHONPATH"] = str(project_root / "src")
        environment["LHF_WORKSPACE_ROOT"] = str(tmp_path)
        parameters = StdioServerParameters(
            command=sys.executable,
            args=["-m", "low_hanging_fruit.mcp_server"],
            cwd=project_root,
            env=environment,
        )
        async with (
            stdio_client(parameters) as (read_stream, write_stream),
            ClientSession(read_stream, write_stream) as session,
        ):
            await session.initialize()
            listed = await session.list_tools()
            names = {tool.name for tool in listed.tools}
            assert "prepare_research_request" in names
            assert "finalize_research_package" in names
            result = await session.call_tool(
                "verify_exact_certificate", {"n": 10, "claimed_total": 100}
            )
            assert result.is_error is False
            assert result.structured_content["status"] == "mechanically_verified"

    asyncio.run(exercise())
