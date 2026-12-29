"""CLI 入口。text/json 双出口共用同一份 Report。"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ._core import SEVERITY_ORDER, analyze, gate_reached

PROG = "spawnguard"


def _render_text(report) -> str:
    lines = [
        f"{PROG} report",
        f"  tasks       : {report.tasks}",
        f"  total_spawns: {report.total_spawns}",
        "  by_task    :",
    ]
    for t, e in sorted(report.by_task.items(), key=lambda kv: -kv[1]["spawns"]):
        lines.append(f"    {t:<20} spawns={e['spawns']:<6} project={e['project']}")
    lines.append("  by_agent   :")
    for agent, e in sorted(report.by_agent.items(), key=lambda kv: -kv[1]["spawns"]):
        lines.append(f"    {agent:<18} spawns={e['spawns']}")
    lines.append("  findings    :")
    for f in sorted(report.findings, key=lambda x: SEVERITY_ORDER.get(x.severity, 9)):
        lines.append(f"  [{f.severity:<8}] {f.rule} {f.where} {f.message}")
        lines.append(f"             evidence: {f.evidence}")
    for n in report.notes:
        lines.append(f"  note: {n}")
    return "\n".join(lines)


def _render_json(report) -> str:
    return json.dumps({
        "tasks": report.tasks,
        "scanned": report.scanned,
        "total_spawns": report.total_spawns,
        "by_task": report.by_task,
        "by_agent": report.by_agent,
        "findings": [{"rule": f.rule, "severity": f.severity, "where": f.where,
                      "message": f.message, "evidence": f.evidence}
                     for f in report.findings],
        "notes": report.notes,
    }, ensure_ascii=False, indent=2)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog=PROG, description="guard against AI agent sub-agent fan-out runaway")
    ap.add_argument("--input", required=True, help="JSON task log with a 'tasks' array")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--fail-on", default="none", choices=["none", "critical", "high", "medium", "low"])
    ap.add_argument("--fan-out-ceiling", type=int, default=50)
    ap.add_argument("--burst-ceiling", type=int, default=20)
    ap.add_argument("--no-log-delete-check", action="store_true", help="skip SG003 log-deletion check")
    args = ap.parse_args(argv)

    path = Path(args.input)
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        print(f"{PROG}: cannot read {args.input}: {e}", file=sys.stderr)
        return 2
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        print(f"{PROG}: invalid JSON in {args.input}: {e}", file=sys.stderr)
        return 2

    report = analyze(data, fan_out_ceiling=args.fan_out_ceiling,
                     burst_ceiling=args.burst_ceiling,
                     log_delete_flag=not args.no_log_delete_check)
    print(_render_json(report) if args.format == "json" else _render_text(report))
    return 1 if gate_reached(report.findings, args.fail_on) else 0


if __name__ == "__main__":
    sys.exit(main())
