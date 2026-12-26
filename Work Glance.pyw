"""Work Glance: a tray icon that opens a popup of every Claude project at work."""
import ctypes
import logging
import os
import queue
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
import winreg
from ctypes import wintypes

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from connect import Connect  # noqa: E402
from phone import Phone  # noqa: E402
from reader import Reader, by_project, counts, note, span  # noqa: E402
from tray import Tray, open_running_copy  # noqa: E402

READ_EVERY = 2  # seconds
SETTLE = 0.7  # seconds in which the tray's own flyout may still move the focus
WIDTH, MARGIN, PAD = 392, 12, 20  # at 100% scale

LIGHT = dict(bg="#FFFFFF", strip="#F5F6F5", line="#E3E5E3", track="#DDE0DD", text="#1B1F1C", dim="#5F6661",
             green="#15803D", amber="#B45309", red="#C42B1C", fill="#16A34A")
DARK = dict(bg="#242625", strip="#1D1F1E", line="#3A3D3B", track="#474B48", text="#F3F5F3", dim="#A9B0AB",
            green="#4ADE80", amber="#FBBF24", red="#FF8A80", fill="#22C55E")

user32 = ctypes.windll.user32
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetAncestor.restype = wintypes.HWND
user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]


def is_dark():
    try:
        key = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as k:
            return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
    except OSError:
        return False


def work_area():
    rect = wintypes.RECT()
    user32.SystemParametersInfoW(0x30, 0, ctypes.byref(rect), 0)
    return rect.left, rect.top, rect.right, rect.bottom


class Popup:
    def __init__(self):
        self.root = root = tk.Tk()
        root.withdraw()
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.title("Work Glance")
        self.k = root.winfo_fpixels("1i") / 96
        family = "Segoe UI Variable Text" if "Segoe UI Variable Text" in tkfont.families() else "Segoe UI"

        def font(size, weight="normal"):
            return tkfont.Font(family=family, size=-self.px(size), weight=weight)

        self.f = dict(project=font(17, "bold"), title=font(14, "bold"), body=font(13), strong=font(13, "bold"), small=font(12))
        self.body = tk.Canvas(root, highlightthickness=0, bd=0)
        self.strip = tk.Canvas(root, highlightthickness=0, bd=0)
        self.strip.tag_bind("phone", "<Button-1>", lambda _: self.events.put("phone"))
        self.strip.tag_bind("phone", "<Enter>", lambda _: self.strip.configure(cursor="hand2"))
        self.strip.tag_bind("phone", "<Leave>", lambda _: self.strip.configure(cursor=""))
        self.body.pack(fill="both", expand=True)
        self.strip.pack(fill="x")

        self.events = queue.Queue()
        self.snap = None
        self.drawn = None
        self.is_open = False
        self.closed_at = 0.0
        self.top = 0  # how far the list is scrolled, in pixels
        self.phone = Phone(HERE)
        self.connect = Connect(self)
        self.tray = Tray(os.path.join(HERE, "icons"), self.events)

        root.bind("<Escape>", lambda _: self.close())
        root.bind_all("<MouseWheel>", self.scroll)
        threading.Thread(target=self.read, daemon=True).start()
        root.after(100, self.poll)

    def px(self, n):
        return max(1, round(n * self.k))

    def frame_of(self, window):
        """The Windows handle of the window's outer frame."""
        return user32.GetAncestor(window.winfo_id(), 2)

    # Data

    def read(self):
        reader = Reader()
        while True:
            try:
                self.phone.snap = snap = reader.snapshot()
                self.events.put(snap)
            except Exception:
                logging.exception("reading the sessions failed")
            time.sleep(READ_EVERY)

    def poll(self):
        try:
            while True:
                event = self.events.get_nowait()
                if event == "quit":
                    self.tray.stop()
                    self.root.destroy()
                    return
                if event == "open":
                    self.open()
                elif event == "toggle":
                    self.toggle()
                elif event == "phone":
                    self.close()
                    self.connect.show(DARK if is_dark() else LIGHT)
                else:
                    self.snap = event
                    self.update_tray()
                    if self.is_open:
                        self.draw()
        except queue.Empty:
            pass
        self.close_if_left()
        self.root.after(100, self.poll)

    def update_tray(self):
        waiting, running, _ = counts(self.snap["sessions"])
        name = f"waiting{min(waiting, 9)}" if waiting else f"running{min(running, 9)}" if running else "idle"
        parts = [f"{running} running"] if running else []
        parts += [f"{waiting} waiting for you"] if waiting else []
        tip = "Claude: " + (", ".join(parts) or "nothing running")
        usage = self.snap["usage"]
        if usage and usage["five_hour"] is not None:
            tip += f"\n5-hour limit {usage['five_hour']}% used"
        self.tray.show(name, tip)

    # Window

    def toggle(self):
        # The click that closed the popup by taking its focus must not reopen it.
        if self.is_open:
            self.close()
        elif time.time() - self.closed_at > 0.4:
            self.open()

    def open(self):
        self.colors = DARK if is_dark() else LIGHT
        self.is_open, self.drawn = True, None
        self.top = 0
        self.opened_at = time.time()
        self.draw()
        self.root.deiconify()
        self.root.update_idletasks()
        hwnd = self.frame_of(self.root)
        round_corners = ctypes.c_int(2)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(wintypes.HWND(hwnd), 33, ctypes.byref(round_corners), 4)
        self.root.lift()
        self.root.focus_force()

    def close(self):
        if self.is_open:
            self.is_open, self.closed_at = False, time.time()
            self.root.withdraw()

    def close_if_left(self):
        """Closes the popup once another window comes to the front."""
        if self.is_open:
            front = user32.GetForegroundWindow()
            if front == self.frame_of(self.root):
                self.behind = None
            elif time.time() - self.opened_at < SETTLE:
                self.behind = front
                self.root.focus_force()
            elif front and front != self.behind:
                self.close()

    def scroll(self, event):
        if self.is_open and self.body.yview() != (0.0, 1.0):
            self.body.yview_scroll(round(-event.delta * self.px(60) / 120), "units")
            self.top = self.body.canvasy(0)

    # Drawing

    def fit(self, text, font, width, lines=1):
        """The text, cut with an ellipsis where it would need more lines."""
        room = width * (lines if lines == 1 else lines - 0.25)
        if font.measure(text) <= room:
            return text
        low, high = 0, len(text)
        while low < high:
            middle = (low + high + 1) // 2
            low, high = (middle, high) if font.measure(text[:middle].rstrip() + "…") <= room else (low, middle - 1)
        return text[:low].rstrip() + "…"

    def text(self, x, y, text, font="body", color="text", width=None, anchor="nw", lines=1):
        """Draws the text and answers the y beneath it."""
        if width:
            text = self.fit(text, self.f[font], width, lines)
        item = self.body.create_text(x, y, text=text, font=self.f[font], fill=self.colors[color], anchor=anchor,
                                     width=width if width and lines > 1 else 0)
        return self.body.bbox(item)[3]

    def bar(self, canvas, x, y, width, part, color):
        height = self.px(4)
        canvas.create_rectangle(x, y, x + width, y + height, fill=self.colors["track"], width=0)
        if part > 0:
            canvas.create_rectangle(x, y, x + max(height, width * min(1, part)), y + height, fill=self.colors[color], width=0)
        return y + height

    def session(self, s, y, left, right, now):
        px, state = self.px, s["state"]
        color = {"waiting": "red", "finished": "dim"}.get(state, "green")
        beside = note(s, now)
        x = left + px(20)
        room = right - x
        self.text(left, y, "✓" if state == "finished" else "●", "title", color)
        self.text(right, y + px(1), beside, "small", "red" if state == "waiting" else "dim", anchor="ne")
        y = self.text(x, y, s["title"], "title" if state != "finished" else "body",
                      width=room - self.f["small"].measure(beside) - px(12))
        if s["folder"]:
            y = self.text(x, y, s["folder"], "small", "dim", room)
        if state == "finished":
            return y + px(12)

        if state == "waiting" and s["waiting_for"]:
            y = self.text(x, y + px(2), f"Needs: {s['waiting_for']}", "body", "red", room)
        if s["task"]:
            y = self.text(x, y + px(3), s["task"], width=room, lines=2)

        steps = s["steps"]
        if steps:
            done = sum(status == "completed" for _, status in steps)
            label = f"{done} of {len(steps)}"
            tail = self.f["small"].measure(label) + px(10)
            y += px(8)
            self.text(right, y - px(1), label, "small", "dim", anchor="ne")
            self.bar(self.body, x, y + px(6), room - tail, done / len(steps), "fill")
            y += px(20)
            for text, status in steps:
                mark, tint = {"completed": ("✓", "green"), "in_progress": ("●", "green")}.get(status, ("○", "dim"))
                is_now = status == "in_progress"
                self.text(x, y, mark, "strong" if is_now else "body", tint)
                y = self.text(x + px(20), y, text, "strong" if is_now else "body", "text" if is_now else "dim",
                              room - px(20)) + px(2)

        lines = [f"Now: {s['now']}"] if s["now"] else []
        lines += [f"In background: {job}" for job in s["jobs"]]
        for line in lines:
            y = self.text(x, y + px(3), line, "small", "dim", room, lines=2)
        return y + px(16)

    def draw(self):
        snap, px, c = self.snap, self.px, self.colors
        width, pad = px(WIDTH), px(PAD)
        now = time.time()
        key = repr((snap and (snap["sessions"], snap["usage"]), int(now // 30), self.phone.on))
        if key == self.drawn:
            return
        self.drawn = key
        self.root.configure(bg=c["bg"])
        self.body.configure(bg=c["bg"])
        self.body.delete("all")

        left, right, y = pad, width - pad, px(16)
        groups = by_project(snap["sessions"]) if snap else []
        idle = counts(snap["sessions"])[2] if snap else 0
        if not snap:
            y = self.text(left, y, "Reading your sessions…", "body", "dim") + px(14)
        elif not groups:
            y = self.text(left, y, "Nothing is running.", "body") + px(14)
        for i, (project, sessions) in enumerate(groups):
            if i:
                self.body.create_line(left, y, right, y, fill=c["line"])
                y += px(14)
            y = self.text(left, y, project, "project", width=right - left) + px(6)
            for s in sessions:
                y = self.session(s, y, left, right, now)
        if idle:
            y = self.text(left, y, f"{idle} idle session{'s' if idle != 1 else ''}", "small", "dim") + px(12)

        strip = self.draw_usage(width, pad, now)
        x0, y0, x1, y1 = work_area()
        height = min(y, round((y1 - y0) * 0.8) - strip)
        self.body.configure(scrollregion=(0, 0, width, y), yscrollincrement=1, width=width, height=height)
        self.top = min(self.top, max(0, y - height))
        self.body.yview_moveto(self.top / y)
        margin = px(MARGIN)
        self.root.geometry(f"{width}x{height + strip}+{x1 - width - margin}+{y1 - height - strip - margin}")

    def draw_usage(self, width, pad, now):
        px, c, canvas = self.px, self.colors, self.strip
        usage = self.snap["usage"] if self.snap else None
        height = px(62)
        canvas.configure(bg=c["strip"], width=width, height=height)
        canvas.delete("all")
        canvas.create_line(0, 0, width, 0, fill=c["line"])
        canvas.create_text(width - pad, px(39), text="Phone is on" if self.phone.on else "Connect phone", font=self.f["small"],
                           fill=c["green"], anchor="ne", tags="phone")
        if not usage:
            canvas.create_text(pad, px(9), text="No usage reading. It comes from the Claude desktop app.", font=self.f["small"], fill=c["dim"], anchor="nw")
            return height
        gap = px(24)
        column = (width - 2 * pad - gap) / 2
        for i, (name, percent) in enumerate((("5-hour limit", usage["five_hour"]), ("Weekly limit", usage["weekly"]))):
            x = pad + i * (column + gap)
            known = percent is not None
            canvas.create_text(x, px(9), text=name, font=self.f["small"], fill=c["dim"], anchor="nw")
            canvas.create_text(x + column, px(9), text=f"{round(percent)}%" if known else "has reset",
                               font=self.f["small"], fill=c["text"], anchor="ne")
            if known:
                self.bar(canvas, x, px(29), column, percent / 100, "red" if percent >= 90 else "amber" if percent >= 70 else "fill")
        canvas.create_text(pad, px(39), text=f"{'Old reading,' if now - usage['at'] > 1200 else 'Used so far, read'} {span(now - usage['at'])} ago", font=self.f["small"],
                           fill=c["dim"], anchor="nw")
        return height


def main():
    log = logging.FileHandler(os.path.join(HERE, "error.log"), delay=True, encoding="utf-8")
    logging.basicConfig(handlers=[log], level=logging.ERROR, format="%(asctime)s %(message)s")
    if open_running_copy():
        return
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
    tk.Tk.report_callback_exception = lambda *problem: logging.error("the popup failed", exc_info=problem[1:])
    try:
        popup = Popup()
        if "--open" in sys.argv:
            popup.events.put("open")
        popup.root.mainloop()
    except Exception:
        logging.exception("stopped")
        raise


if __name__ == "__main__":
    main()
