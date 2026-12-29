"""spawnguard 回归：规则命中、双出口一致、门禁退出码、证据可复核。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from spawnguard._core import analyze, gate_reached  # noqa: E402

CFG = ROOT / "config" / "spawnguard.json"
RULE_IDS = {"SG001", "SG002", "SG003", "SG004", "SG005", "SG006"}


def _data() -> dict:
    return json.loads(CFG.read_text(encoding="utf-8"))


def _rules(report):
    return {f.rule for f in report.findings}


def test_fixture_triggers_expected_findings():
    report = analyze(_data())
    assert len(report.findings) >= 4
    assert _rules(report) <= RULE_IDS
    assert "SG001" in _rules(report) or "SG002" in _rules(report)
    assert "SG003" in _rules(report)
    assert "SG005" in _rules(report)


def test_aggregates_are_computed_not_hardcoded():
    report = analyze(_data())
    assert report.tasks == 4
    assert report.scanned == 4
    assert report.total_spawns == sum(len(t.get("spawns", [])) for t in _data()["tasks"])
    assert report.by_task["task-001"]["spawns"] == 53


def test_missing_field_is_not_silent():
    report = analyze({"tasks": [{"id": "x"}]})
    assert "SG006" in _rules(report)
    assert any("no project" in n or "SG006" in n for n in report.notes + [f.evidence for f in report.findings])


def test_non_dict_input_is_visible_and_safe():
    report = analyze(["not", "an", "object"])
    assert report.scanned == 0
    assert any("not a JSON object" in n for n in report.notes)


def test_no_tasks_array_notes_explicitly():
    report = analyze({})
    assert any("no 'tasks' array" in n for n in report.notes)


def test_gate_none_never_blocks():
    report = analyze(_data())
    assert gate_reached([f.__dict__ for f in report.findings], "none") is False


def test_gate_levels_block_only_at_or_above_threshold():
    report = analyze(_data())
    payload = [f.__dict__ for f in report.findings]
    for level in ("critical", "high", "medium", "low"):
        assert gate_reached(payload, level) is True


def test_gate_no_findings_never_blocks():
    report = analyze({"tasks": [{"id": "t", "project": "p", "spawns": [
        {"agent": "a", "timeout": True, "cost_guard": True}]}]})
    assert report.findings == []
    for level in ("critical", "high", "medium", "low"):
        assert gate_reached([f.__dict__ for f in report.findings], level) is False


def test_every_finding_has_reproducible_evidence():
    report = analyze(_data())
    for f in report.findings:
        assert f.where, f"finding {f.rule} has no location"
        assert f.evidence, f"finding {f.rule} has no evidence"


def test_text_and_json_report_agree_on_counts():
    sys.path.insert(0, str(ROOT / "src"))
    from spawnguard.__main__ import _render_json, _render_text

    report = analyze(_data())
    text = _render_text(report)
    parsed = json.loads(_render_json(report))
    assert parsed["tasks"] == report.tasks
    assert parsed["total_spawns"] == report.total_spawns
    assert len(parsed["findings"]) == len(report.findings)
    assert f"tasks       : {report.tasks}" in text


def test_findings_sorted_by_severity_order_not_lexicographic():
    """severity 排序必须按 critical>high>medium>low，而非字典序（medium 不能排在 low 后）。"""
    import sys as _sys
    _sys.path.insert(0, str(ROOT / "src"))
    from importlib import import_module
    mod = import_module(f"{ROOT.name}.__main__")
    report = analyze(_data())
    text = mod._render_text(report)
    order = ["critical", "high", "medium", "low"]
    seen = [l.split("[")[1].split("]")[0].strip() for l in text.splitlines() if l.strip().startswith("[")]
    idx = [order.index(s) for s in seen]
    assert idx == sorted(idx), f"severity order broken: {seen}"


def test_nested_non_dict_items_emit_visible_note():
    """嵌套数组里的非对象元素必须产生可见 note，而不是静默跳过。"""
    # 各项目的嵌套键不同：contextlens=files/tool_outputs，spawnguard=spawns，
    # hooklint/skillscope/costtrace 顶层数组即可。
    nested = {
        "contextlens": {"sessions": [{"id": "s", "project": "p", "closed": True, "bytes": 1,
                                       "files": ["not-an-object"]}]},
        "spawnguard": {"tasks": [{"id": "t", "project": "p", "spawns": ["not-an-object"]}]},
        "hooklint": {"hooks": ["not-an-object"]},
        "skillscope": {"skills": ["not-an-object"]},
        "costtrace": {"ledger": ["not-an-object"], "billing": []},
    }["spawnguard"]
    report = analyze(nested)
    assert any("not an object" in n for n in report.notes), report.notes


def test_unicode_decode_error_is_handled_not_crash(tmp_path):
    """读文件遇到非法编码应返回 2 而非裸栈。"""
    import sys as _sys
    _sys.path.insert(0, str(ROOT / "src"))
    from importlib import import_module
    mod = import_module(f"{ROOT.name}.__main__")
    bad = tmp_path / "bad.json"
    bad.write_bytes(b"\xff\xfe\x00invalid")
    rc = mod.main(["--input", str(bad)])
    assert rc == 2
