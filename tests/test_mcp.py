"""Tests for all 5 read-only FastMCP tools, path sandboxing, and mounted /mcp HTTP endpoint."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient
from fastmcp import Client

from backend.app.main import app
from backend.app.mcp_server import mcp, resolve_sample_manual_path


def _extract_payload(call_result):
    if getattr(call_result, "data", None) is not None:
        return call_result.data
    if getattr(call_result, "structured_content", None) is not None:
        return call_result.structured_content
    text = call_result.content[0].text
    return json.loads(text)


async def test_fastmcp_tools_contract() -> None:
    async with Client(mcp) as client:
        tools = await client.list_tools()
        tool_names = {t.name for t in tools}
        assert tool_names == {
            "list_sample_manuals",
            "parse_and_extract_manual",
            "get_loto_safety_checklist",
            "get_spare_parts_bom",
            "query_torque_and_intervals",
        }
        for tool in tools:
            assert tool.annotations is not None
            assert tool.annotations.read_only_hint is True
            assert tool.annotations.destructive_hint is False

        samples = _extract_payload(await client.call_tool("list_sample_manuals", {}))
        assert len(samples) == 3

        full = _extract_payload(
            await client.call_tool(
                "parse_and_extract_manual",
                {"manual_id_or_path": "centrifugal_pump_sop"},
            )
        )
        assert full["spec"]["document_id"] == "SOP-CP400-REV4"

        loto = _extract_payload(
            await client.call_tool(
                "get_loto_safety_checklist",
                {"manual_id": "nr12_loto_procedure"},
            )
        )
        assert loto["total_steps"] == 7

        bom = _extract_payload(
            await client.call_tool(
                "get_spare_parts_bom",
                {"manual_id": "mixproof_valve_maintenance"},
            )
        )
        assert bom["total_items"] == 5

        tq = _extract_payload(
            await client.call_tool(
                "query_torque_and_intervals",
                {"manual_id": "centrifugal_pump_sop", "component_query": "seal"},
            )
        )
        assert len(tq["torque_specs"]) >= 1
        assert len(tq["maintenance_intervals"]) >= 1


def test_mcp_path_traversal_denied() -> None:
    with pytest.raises(ValueError, match="Access denied"):
        resolve_sample_manual_path("../../etc/passwd")
    with pytest.raises(ValueError, match="Access denied"):
        resolve_sample_manual_path("/etc/passwd")


def test_mcp_streamable_http_endpoint_mounted() -> None:
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "pytest-client", "version": "1.0.0"},
        },
    }
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    with TestClient(app) as client:
        for path in ("/mcp", "/mcp/"):
            res = client.post(path, json=payload, headers=headers, follow_redirects=False)
            assert res.status_code == 200, f"Expected 200 for {path}, got {res.status_code}"
            assert "MaintSpec AI" in res.text
