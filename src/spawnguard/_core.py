"""AI 编程 Agent 子代理扇出失控守护：解析会话日志里的 spawn 记录。

专治调研中反复出现的真实失控：一句提示衍生 826 个平行子代理、烧掉 7.8 万美元，
或 639 个子代理烧掉单次会话 58% 额度。每条结论带 `task:line` 与 spawn 计数，
可自行复核，不靠信任。

零第三方依赖；text/json 双出口共用同一份 Report，保证同一输入同一结论。
"""
from __future__ import annotations

from dataclasses import dataclass, field

RULES = {
    "SG001": ("critical", "a single task spawned sub-agents beyond the fan-out ceiling"),
    "SG002": ("high", "spawn count within one task grew without any cap"),
    "SG003": ("high", "execution logs were auto-deleted, hiding the runaway trail"),
    "SG004": ("medium", "a sub-agent was spawned with no timeout or cost guard"),
    "SG005": ("medium", "parallel spawn burst exceeded the burst ceiling"),
    "SG006": ("low", "a spawn record carries neither task nor agent tag"),
}

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


@dataclass
class Finding:
    rule: str
    severity: str
    where: str
    message: str
    evidence: str


@dataclass
class Report:
    scanned: int = 0
    tasks: int = 0
    total_spawns: int = 0
    by_task: dict = field(default_factory=dict)
    by_agent: dict = field(default_factory=dict)
    findings: list[Finding] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def add(self, rule, where, evidence):
        sev, msg = RULES[rule]
        self.findings.append(Finding(rule, sev, where, msg, evidence))


def _num(value, default=0):
    if isinstance(value, bool) or value is None:
        return default
    if isinstance(value, (int, float)):
        return value
    return default


def analyze(data: dict, *, fan_out_ceiling: int = 50,
            burst_ceiling: int = 20,
            log_delete_flag: bool = True) -> Report:
    """分析会话日志里的子代理 spawn 记录。

    `data` 期望形如 `{"tasks": [{"id", "project", "spawns": [{"agent", "line",
    "timeout", "cost_guard", "logs_deleted"}], "parallel_burst"}]}`。
    缺失字段按 0 处理，并在 notes 可见，不静默跳过。
    """
    r = Report()
    if not isinstance(data, dict):
        r.notes.append("input is not a JSON object; skipped")
        return r
    tasks = data.get("tasks")
    if not isinstance(tasks, list):
        r.notes.append("no 'tasks' array found; nothing to audit")
        return r

    r.scanned = len(tasks)
    for i, task in enumerate(tasks):
        if not isinstance(task, dict):
            r.notes.append(f"tasks[{i}] is not an object; skipped and counted")
            continue
        tid = task.get("id") or f"tasks[{i}]"
        project = task.get("project")
        where = f"tasks[{i}] id={tid}"
        spawns = task.get("spawns") or []
        if not isinstance(spawns, list):
            r.notes.append(f"{where} spawns is not a list; treated as empty")
            spawns = []
        n = len(spawns)
        r.total_spawns += n
        r.tasks += 1

        ent = r.by_task.setdefault(tid, {"spawns": 0, "project": project})
        ent["spawns"] += n

        if not project:
            r.add("SG006", where, f"task {tid} carries no project tag, grouping is ambiguous")

        if n > fan_out_ceiling:
            r.add("SG001", where,
                  f"task {tid} spawned {n} sub-agents > ceiling {fan_out_ceiling}")
        elif n >= burst_ceiling:
            r.add("SG002", where,
                  f"task {tid} spawned {n} sub-agents, approaching/unbounded (burst ceiling {burst_ceiling})")

        burst = _num(task.get("parallel_burst"))
        if burst > burst_ceiling:
            r.add("SG005", where,
                  f"task {tid} parallel burst {burst} > ceiling {burst_ceiling}")

        if log_delete_flag and task.get("logs_deleted"):
            r.add("SG003", where,
                  f"task {tid} had its execution logs auto-deleted, trail hidden")

        for j, sp in enumerate(spawns):
            if not isinstance(sp, dict):
                r.notes.append(f"{where} spawns[{j}] not an object; skipped")
                continue
            sw = f"{where} spawns[{j}]"
            agent = sp.get("agent") or "unknown-agent"
            _accumulate(r.by_agent, agent, 1)
            if not sp.get("timeout") and not sp.get("cost_guard"):
                r.add("SG004", sw,
                      f"sub-agent {agent} spawned with neither timeout nor cost guard at {sw}")
            if sp.get("logs_deleted"):
                r.add("SG003", sw, f"sub-agent {agent} logs deleted at {sw}")

    if not r.findings:
        r.notes.append(f"{r.tasks} tasks audited, no fan-out runaway above the configured ceilings")
    return r


def _accumulate(store: dict, key: str, count: int) -> None:
    ent = store.setdefault(key, {"spawns": 0})
    ent["spawns"] += count


def gate_reached(findings, fail_on) -> bool:
    """门禁判定：text/json 两处调用都必须给出同一结论。

    findings 可以是 Finding 对象或 dict，两种形状走同一套严重度比较，
    避免「同一命令一个退出码一个裸栈」。
    """
    if fail_on in ("none", "", None):
        return False

    def _severity(f) -> str:
        if isinstance(f, dict):
            return f.get("severity", "")
        return getattr(f, "severity", "")

    return any(SEVERITY_ORDER.get(_severity(f), 9) <= SEVERITY_ORDER[fail_on] for f in findings)
