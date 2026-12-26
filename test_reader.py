import json, os, tempfile, unittest
from reader import Reader, Transcript, apply_plan, by_project, is_alive, project_of

NOW = 1_800_000_000


def row(**k):
    return (json.dumps(k, separators=(",", ":")) + "\n").encode()


def use(id, name, stop=None, **args):
    return row(type="assistant", isSidechain=False, message={"stop_reason": stop, "content": [
        {"type": "tool_use", "id": id, "name": name, "input": args}]})


def result(id, extra=None, at="2027-01-15T07:00:00Z"):
    return row(type="user", timestamp=at, toolUseResult=extra, message={"content": [
        {"type": "tool_result", "tool_use_id": id, "content": "ok"}]})


def prompt(text, kind="human"):
    return row(type="user", origin={"kind": kind}, message={"content": text})


PLAN = "mcp__ccd_turn__update_plan"
ITEMS = [{"content": c, "status": s} for c, s in (("A", "in_progress"), ("B", "pending"), ("C", "pending"))]


class Plan(unittest.TestCase):
    def test_moves(self):
        steps = apply_plan([], {"items": ITEMS})
        steps = apply_plan(steps, {"advance": True})
        self.assertEqual([s[1] for s in steps], ["completed", "in_progress", "pending"])
        steps = apply_plan(steps, {"done": [2, 9], "start": 3})
        self.assertEqual([s[1] for s in steps], ["completed", "completed", "in_progress"])


class Names(unittest.TestCase):
    def test_projects(self):
        for cwd, want in {
            r"E:\Claude\Podcast": ("Podcast", ""),
            r"E:\Claude\Podcast\Website": ("Podcast", "Website"),
            r"D:\OneDrive\Desktop\Claude\notes": ("notes", ""),
            r"D:\Projects\Client - Job\01 - Videos": ("Client - Job", "01 - Videos"),
            r"C:\Users\Me\AppData\Local\Claude-Data\x\scratch-workspaces\a": ("No project", ""),
            r"E:\Claude": ("Claude", ""),
            "": ("No project", ""),
        }.items():
            self.assertEqual(project_of(cwd), want, cwd)


class Log(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "s.jsonl")
        self.log = Transcript(self.path)

    def add(self, *rows):
        with open(self.path, "ab") as f:
            f.write(b"".join(rows))
        self.log.refresh()

    def test_prompt_plan_and_calls(self):
        self.add(prompt("Make a film"), use("p", PLAN, intro="Making it.", items=ITEMS), use("1", "Bash", description="Render"))
        self.assertEqual((self.log.task, list(self.log.calls.values())), ("Making it.", ["Render"]))
        self.add(result("1"))
        self.assertEqual(self.log.calls, {})
        self.add(row(type="assistant", message={"stop_reason": "end_turn", "content": [{"type": "text", "text": "done"}]}))
        self.assertEqual(self.log.steps[0][1], "completed")
        self.add(prompt("Next"))
        self.assertEqual((self.log.task, self.log.steps), ("Next", []))

    def test_half_written_row_waits(self):
        whole = prompt("Hello")
        self.add(whole[:20])
        self.assertEqual(self.log.task, "")
        self.add(whole[20:])
        self.assertEqual(self.log.task, "Hello")

    def test_background_job(self):
        self.add(use("1", "Bash", description="Render all"), result("1", {"backgroundTaskId": "b1"}))
        self.assertEqual([j[0] for j in self.log.jobs.values()], ["Render all"])
        note = "<task-notification> <task-id>b1</task-id> <status>completed</status>"
        self.add(prompt("Tell me about " + note))  # a mention is not an ending
        self.assertIn("b1", self.log.jobs)
        self.add(row(type="queue-operation", content=note))
        self.assertEqual(self.log.jobs, {})

    def test_step_stays_open_while_its_job_runs(self):
        end = row(type="assistant", message={"stop_reason": "end_turn", "content": []})
        self.add(use("p", PLAN, items=ITEMS), use("1", "Bash"), result("1", {"backgroundTaskId": "b1"}), end)
        self.assertEqual(self.log.steps[0][1], "in_progress")
        self.add(row(type="queue-operation", content="<task-notification> <task-id>b1</task-id> <status>completed</status>"), end)
        self.assertEqual(self.log.steps[0][1], "completed")

    def test_terminal_task_lists(self):
        self.add(prompt("Go"), use("t", "TodoWrite", todos=ITEMS))
        self.assertEqual([t[1] for t in self.log.tasks.values()], ["in_progress", "pending", "pending"])
        self.add(use("t", "TodoWrite", todos=[]), use("1", "TaskCreate", subject="One", description="d"),
                 result("1", {"task": {"id": "7", "subject": "One"}}), use("2", "TaskUpdate", taskId="7", status="in_progress"))
        self.assertEqual((self.log.tasks, self.log.calls), ({"7": ["One", "in_progress"]}, {}))
        self.add(prompt("More"))
        self.assertEqual(len(self.log.tasks), 1)
        self.add(use("3", "TaskUpdate", taskId="7", status="completed"), prompt("New"))
        self.assertEqual(self.log.tasks, {})

    def test_subagent_rows_do_not_count(self):
        self.add(row(type="assistant", isSidechain=True, message={"content": [
            {"type": "tool_use", "id": "x", "name": "Bash", "input": {}}]}))
        self.assertEqual(self.log.calls, {})


class Board(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        os.makedirs(self.root + "/sessions")
        os.makedirs(self.root + "/projects/p")
        os.makedirs(self.root + "/Claude-Data/app")

    def session(self, pid, status, cwd=r"E:\Claude\Podcast", ago=60, rows=b"", **k):
        with open(f"{self.root}/sessions/{pid}.json", "w") as f:
            json.dump(dict(pid=pid, sessionId=f"s{pid}", cwd=cwd, name=f"n{pid}", status=status, startedAt=0,
                           statusUpdatedAt=(NOW - ago) * 1000, **k), f)
        with open(f"{self.root}/projects/p/s{pid}.jsonl", "wb") as f:
            f.write(rows)

    def snap(self, dead=()):
        return Reader(self.root, [self.root + "/Claude-Data/*/plan-usage-history.json"], lambda pid, _: pid not in dead).snapshot(NOW)

    def test_states_order_and_dead(self):
        job = use("1", "Bash", description="Render") + result("1", {"backgroundTaskId": "b"})
        self.session(1, "idle", ago=9999)
        self.session(2, "busy")
        self.session(3, "waiting", cwd=r"E:\Claude\AOD", waitingFor="permission prompt")
        self.session(4, "idle", ago=9999, rows=job)
        self.session(5, "idle", ago=120)
        self.session(6, "busy")
        snap = self.snap(dead={6})
        self.assertEqual([(s["title"], s["state"]) for s in snap["sessions"]],
                         [("n3", "waiting"), ("n2", "running"), ("n4", "background"), ("n5", "finished"), ("n1", "idle")])
        self.assertEqual([p for p, _ in by_project(snap["sessions"])], ["AOD", "Podcast"])

    def test_job_of_an_earlier_process_is_over(self):
        job = use("1", "Bash", description="Render") + result("1", {"backgroundTaskId": "b"}, "2020-01-01T00:00:00Z")
        self.session(1, "idle", ago=9999, rows=job)
        path = f"{self.root}/sessions/1.json"
        with open(path) as f:
            rec = json.load(f)
        with open(path, "w") as f:
            json.dump({**rec, "startedAt": NOW * 1000}, f)
        self.assertEqual(self.snap()["sessions"][0]["state"], "idle")

    def test_usage(self):
        path = self.root + "/Claude-Data/app/plan-usage-history.json"
        self.assertIsNone(self.snap()["usage"])
        for ago, five in ((600, 38), (6 * 3600, None)):
            with open(path, "w") as f:
                json.dump({"samples": [{"t": 1, "u": {"fh": 1}}, {"t": (NOW - ago) * 1000, "u": {"fh": 38, "sd": 27}}]}, f)
            self.assertEqual(self.snap()["usage"], {"at": NOW - ago, "five_hour": five, "weekly": 27})

    def test_usage_from_before_a_reset(self):
        path = self.root + "/Claude-Data/app/plan-usage-history.json"
        hit = row(type="assistant", quotaLimits={"rateLimitType": "five_hour", "resetsAt": NOW - 2500}, message={"content": []})
        self.session(1, "busy", rows=hit)
        for ago, five in ((2499, None), (3000, None), (600, 38)):
            with open(path, "w") as f:
                json.dump({"samples": [{"t": (NOW - ago) * 1000, "u": {"fh": 38, "sd": 27}}]}, f)
            self.assertEqual(self.snap()["usage"], {"at": NOW - ago, "five_hour": five, "weekly": 27})

    def test_own_process(self):
        self.assertTrue(is_alive(os.getpid()))
        self.assertFalse(is_alive(os.getpid(), "134426952218897800"))
        self.assertFalse(is_alive(4_000_000_001))


if __name__ == "__main__":
    unittest.main()
