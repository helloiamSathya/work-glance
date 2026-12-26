"""Reads what every Claude Code session on this PC is doing.

Read-only. Sources, all written by Claude itself:
  ~/.claude/sessions/<pid>.json          one per open session: name, folder, status
  ~/.claude/projects/*/<session>.jsonl   its transcript: plan, tool calls, background jobs
  plan-usage-history.json                plan limits, sampled by the desktop app (USAGE_FILES)
"""
import ctypes
import glob
import json
import os
import re
import time
from ctypes import wintypes
from datetime import datetime

CLAUDE = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
# Where the desktop app keeps its data depends on how it was installed.
USAGE_FILES = [os.path.join(os.environ.get(root, ""), folder, "plan-usage-history.json") for root, folder in (
    ("LOCALAPPDATA", r"Claude-Data\*"),
    ("APPDATA", "Claude"),
    ("LOCALAPPDATA", r"Packages\Claude_*\LocalCache\Roaming\Claude"),
)]
PLAN_TOOL = "mcp__ccd_turn__update_plan"
QUIET_TOOLS = {PLAN_TOOL, "MarkChapter", "ToolSearch", "TodoWrite", "TaskCreate", "TaskUpdate", "TaskList", "TaskGet"}
FINISHED_FOR = 3600  # seconds a finished session stays listed
ORDER = ["waiting", "running", "background", "finished", "idle"]

ROWS = (b'"type":"assistant"', b'"type":"user"', b'"type":"queue-operation"', b'"type":"attachment"')
TASK_END = re.compile(r"\s*<task-notification>.*?<task-id>([^<]+)</task-id>.*?<status>", re.S)


def one_line(text, limit=300):
    line = " ".join(str(text).split())
    return line if len(line) <= limit else line[: limit - 1] + "…"


def apply_plan(steps, args):
    """The steps after one plan update: `items` replaces them, `advance` moves
    on by one, `done` and `start` name steps counted from 1."""
    if isinstance(args.get("items"), list):
        return [
            [one_line(i["content"], 160), i.get("status", "pending")]
            for i in args["items"]
            if isinstance(i, dict) and i.get("content")
        ]
    steps = [list(s) for s in steps]
    if args.get("advance") is True:
        finish_current(steps)
        for step in steps:
            if step[1] == "pending":
                step[1] = "in_progress"
                break
        return steps
    for n in args.get("done") or []:
        if isinstance(n, int) and 0 < n <= len(steps):
            steps[n - 1][1] = "completed"
    n = args.get("start")
    if isinstance(n, int) and 0 < n <= len(steps):
        steps[n - 1][1] = "in_progress"
    return steps


def finish_current(steps):
    for step in steps:
        if step[1] == "in_progress":
            step[1] = "completed"


def call_label(name, args):
    if str(args.get("description") or "").strip():
        return one_line(args["description"], 120)
    label = name.split("__")[-1].replace("_", " ")
    path = args.get("file_path") or args.get("path")
    return f"{label} {re.split(r'[\\/]', path)[-1]}" if isinstance(path, str) else label


def project_of(cwd):
    """(project, folder inside it): the folder under one named exactly "Claude",
    else under "Projects", else the last folder."""
    parts = [p for p in re.split(r"[\\/]", cwd or "") if p]
    lower = [p.lower() for p in parts]
    if "scratch-workspaces" in lower:
        return "No project", ""
    for anchor in ("claude", "projects"):
        if anchor in lower[:-1]:
            at = lower.index(anchor) + 1
            return parts[at], " / ".join(parts[at + 1 :])
    return (parts[-1] if parts else "No project"), ""


def seconds(stamp):
    try:
        return datetime.fromisoformat(stamp).timestamp()
    except (TypeError, ValueError):
        return 0.0


class Transcript:
    """One session's plan, running calls and background jobs, kept up to date by
    reading only what was added since the last look."""

    def __init__(self, path):
        self.path = path
        self.resets = {}  # limit type -> when it resets, told by Claude when the limit was hit
        self.reset()

    def reset(self):
        self.offset = 0
        self.task = ""
        self.steps = []  # the desktop app's plan
        self.tasks = {}  # a terminal session's own task list: id -> [text, status]
        self.calls = {}  # tool_use id -> label, until its result arrives
        self.labels = {}  # tool_use id -> label, to name a background job
        self.jobs = {}  # background job id -> (label, started)

    def refresh(self):
        try:
            if os.path.getsize(self.path) < self.offset:
                self.reset()
            with open(self.path, "rb") as f:
                f.seek(self.offset)
                for line in f:
                    if not line.endswith(b"\n"):
                        break  # still being written: read it next time
                    self.offset += len(line)
                    self.feed(line)
        except OSError:
            pass

    def feed(self, line):
        if b'"type":"api-request' in line or not any(r in line for r in ROWS):
            return
        try:
            row = json.loads(line)
        except ValueError:
            return
        if row.get("isSidechain"):
            return
        kind = row.get("type")
        if kind == "assistant":
            self.on_assistant(row)
        elif kind == "user":
            self.on_user(row)
        elif kind == "queue-operation":
            self.on_text(row.get("content"))
        elif kind == "attachment":
            self.on_text((row.get("attachment") or {}).get("prompt"))

    def on_assistant(self, row):
        quota = row.get("quotaLimits")
        if isinstance(quota, dict) and isinstance(quota.get("resetsAt"), (int, float)):
            self.resets[quota.get("rateLimitType")] = quota["resetsAt"]
        message = row.get("message") or {}
        for block in message.get("content") or []:
            if not isinstance(block, dict) or block.get("type") != "tool_use":
                continue
            name, args = block.get("name", ""), block.get("input") or {}
            if name == PLAN_TOOL:
                self.steps = apply_plan(self.steps, args)
                if str(args.get("intro") or "").strip():
                    self.task = one_line(args["intro"])
            elif name == "TodoWrite":
                self.tasks = dict(enumerate(apply_plan([], {"items": args.get("todos") or []})))
            elif name == "TaskUpdate" and args.get("taskId") in self.tasks:
                if args.get("status") == "deleted":
                    del self.tasks[args["taskId"]]
                elif args.get("status"):
                    self.tasks[args["taskId"]][1] = args["status"]
            elif name == "TaskStop":
                self.jobs.pop(args.get("task_id"), None)
            if name not in QUIET_TOOLS:
                self.calls[block["id"]] = self.labels[block["id"]] = call_label(name, args)
        if message.get("stop_reason") == "end_turn":
            if not self.jobs:  # else the step goes on in the background
                finish_current(self.steps)
            self.calls.clear()

    def on_user(self, row):
        content = (row.get("message") or {}).get("content")
        blocks = content if isinstance(content, list) else [{"type": "text", "text": content}]
        result = row.get("toolUseResult")
        made = result.get("task") if isinstance(result, dict) else None
        if isinstance(made, dict) and made.get("id") and made.get("subject"):
            self.tasks.setdefault(made["id"], [one_line(made["subject"], 160), made.get("status", "pending")])
        for block in blocks:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_result":
                label = self.calls.pop(block.get("tool_use_id"), None)
                label = label or self.labels.get(block.get("tool_use_id"), "Background job")
                if isinstance(result, dict):
                    job = result.get("backgroundTaskId")
                    if not job and result.get("status") == "async_launched":
                        job = result.get("agentId")
                    if job:
                        self.jobs[job] = (label, seconds(row.get("timestamp")))
        text = " ".join(b.get("text") or "" for b in blocks if isinstance(b, dict) and b.get("type") == "text")
        if (row.get("origin") or {}).get("kind") == "human" and text.strip():
            self.task, self.steps = one_line(text), []
            if all(status == "completed" for _, status in self.tasks.values()):
                self.tasks = {}  # unfinished ones carry over to the next prompt
            self.calls.clear()
        elif text.startswith("[Request interrupted"):
            self.calls.clear()
        else:
            self.on_text(text)

    def on_text(self, text):
        ended = TASK_END.match(text) if isinstance(text, str) else None
        if ended:
            self.jobs.pop(ended.group(1), None)


_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
_k32.OpenProcess.restype = wintypes.HANDLE
_k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
_k32.CloseHandle.argtypes = [wintypes.HANDLE]
_k32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
_k32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]


def is_alive(pid, started=None):
    """Whether this very process still runs; `started` tells a reused pid apart."""
    handle = _k32.OpenProcess(0x1000, False, int(pid))
    if not handle:
        return False
    try:
        code = wintypes.DWORD()
        if _k32.GetExitCodeProcess(handle, ctypes.byref(code)) and code.value != 259:
            return False
        times = [wintypes.FILETIME() for _ in range(4)]
        if not started or not _k32.GetProcessTimes(handle, *map(ctypes.byref, times)):
            return True
        born = (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
        return abs(born - int(started)) < 20_000_000  # within 2 s
    finally:
        _k32.CloseHandle(handle)


def read_json(path, held):
    """The file's JSON, or the last good value while it is being rewritten."""
    try:
        with open(path, encoding="utf-8") as f:
            held[path] = json.load(f)
    except (OSError, ValueError):
        if not os.path.exists(path):
            held.pop(path, None)
    return held.get(path)


class Reader:
    def __init__(self, claude=CLAUDE, usage_files=USAGE_FILES, alive=is_alive):
        self.claude = claude
        self.usage_files = usage_files
        self.alive = alive
        self.held = {}
        self.transcripts = {}

    def transcript(self, session_id):
        if session_id not in self.transcripts:
            found = glob.glob(os.path.join(glob.escape(self.claude), "projects", "*", session_id + ".jsonl"))
            if not found:
                return None
            self.transcripts[session_id] = Transcript(max(found, key=os.path.getmtime))
        self.transcripts[session_id].refresh()
        return self.transcripts[session_id]

    def sessions(self, now):
        records = {}
        for path in glob.glob(os.path.join(glob.escape(self.claude), "sessions", "*.json")):
            rec = read_json(path, self.held)
            if not isinstance(rec, dict) or not rec.get("sessionId"):
                continue
            if not self.alive(rec.get("pid", 0), rec.get("procStart")):
                continue
            other = records.get(rec["sessionId"])
            if not other or rec.get("updatedAt", 0) > other.get("updatedAt", 0):
                records[rec["sessionId"]] = rec

        out = []
        for session_id, rec in records.items():
            log = self.transcript(session_id)
            since = rec.get("statusUpdatedAt", 0) / 1000
            # A job started before this process did ended with the old one.
            born = rec.get("startedAt", 0) / 1000
            jobs = [label for label, at in log.jobs.values() if at >= born] if log else []
            status = rec.get("status")
            if status == "waiting":
                state = "waiting"
            elif status == "busy":
                state = "running"
            elif jobs:
                state = "background"
            else:
                state = "finished" if now - since < FINISHED_FOR else "idle"
            calls = list(log.calls.values()) if log else []
            project, folder = project_of(rec.get("cwd"))
            out.append({
                "id": session_id,
                "title": one_line(rec.get("name") or "Untitled session", 120),
                "project": project,
                "folder": folder,
                "state": state,
                "since": since,
                "waiting_for": rec.get("waitingFor"),
                "task": log.task if log else "",
                "steps": (log.steps or list(log.tasks.values())) if log else [],
                "now": calls[-1] if calls and state == "running" else None,
                "jobs": jobs,
            })
        out.sort(key=lambda s: (ORDER.index(s["state"]), -s["since"]))
        return out

    def usage(self, now):
        """The app's newest sample of the plan limits, or None."""
        paths = [path for pattern in self.usage_files for path in glob.glob(pattern)]
        best = None
        for path in paths:
            samples = (read_json(path, self.held) or {}).get("samples") or []
            for sample in samples[-1:]:
                if not best or sample.get("t", 0) > best["t"]:
                    best = sample
        if not best:
            return None
        at, used = best["t"] / 1000, best.get("u") or {}

        def fresh(key, hours, kind):
            # A reading from before a reset, or older than its own window, says
            # nothing about the present one. The app may save the old number at
            # the very moment of the reset, hence the extra minute.
            past = [log.resets[kind] for log in self.transcripts.values() if log.resets.get(kind, now + 1) <= now]
            if now - at >= hours * 3600 or any(at < reset + 60 for reset in past):
                return None
            return used.get(key)

        return {"at": at, "five_hour": fresh("fh", 5, "five_hour"), "weekly": fresh("sd", 168, "seven_day")}

    def snapshot(self, now=None):
        now = now or time.time()
        return {"now": now, "sessions": self.sessions(now), "usage": self.usage(now)}


def by_project(sessions):
    """[(project, sessions)], the project that needs you or is running first."""
    groups = {}
    for s in sessions:
        if s["state"] != "idle":
            groups.setdefault(s["project"], []).append(s)
    return list(groups.items())


def counts(sessions):
    """(waiting, running, idle); work that goes on in the background counts as running."""
    states = [s["state"] for s in sessions]
    return states.count("waiting"), states.count("running") + states.count("background"), states.count("idle")


def note(s, now):
    """The few words beside a session's title."""
    since = span(now - s["since"])
    return {"waiting": "Waiting for you", "running": since, "background": "In background",
            "finished": f"Finished {since} ago"}[s["state"]]


def span(secs):
    minutes = int(max(0, secs) // 60)
    if minutes < 1:
        return "under 1 min"
    if minutes < 60:
        return f"{minutes} min"
    if minutes < 1440:
        return f"{minutes // 60} h {minutes % 60} min"
    return f"{minutes // 1440} d {minutes // 60 % 24} h"


if __name__ == "__main__":
    began = time.time()
    snap = Reader().snapshot()
    print(f"read in {time.time() - began:.1f} s   usage {snap['usage']}")
    for project, sessions in by_project(snap["sessions"]):
        print(f"\n{project}")
        for s in sessions:
            print(f"  [{s['state']}] {s['title']} ({s['folder']}) {span(snap['now'] - s['since'])}")
            print(f"     task: {s['task'][:110]}\n     now: {s['now']}  jobs: {s['jobs']}")
            for text, status in s["steps"]:
                print(f"     {status:12} {text}")
    print("\nidle:", sum(s["state"] == "idle" for s in snap["sessions"]))
