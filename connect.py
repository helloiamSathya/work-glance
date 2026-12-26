"""The window that connects a phone: a switch, a QR code and whether a phone has come."""
import ctypes
import os
import time
import tkinter as tk
from ctypes import wintypes

import qr

WIDTH, PAD = 340, 24  # at 100% scale
OFF = "Open Work Glance on your phone while it is on the same Wi-Fi or network as this PC.\n\nNothing goes to the internet."
STEPS = ("Scan the code with your phone's camera.",
         "If Windows asks about Python, choose Allow. That is Work Glance.",
         "Add the page to your phone's home screen to keep it.")
SLOW = 40  # seconds without a phone before the window says what to check
STUCK = "No phone yet. Check that it is on the same network, and that Windows Firewall allows Python."
CARE = ("Anyone on this network who has the code can see your project names and steps, and the link is not encrypted. "
        "Use it at home or at work, not on public Wi-Fi. New code disconnects every phone.")


class Connect:
    def __init__(self, popup):
        self.popup, self.phone, self.window = popup, popup.phone, None

    def show(self, colors):
        if self.window:
            self.close()
        self.c, self.drawn, self.since = colors, None, time.time()
        self.window = w = tk.Toplevel(self.popup.root)
        w.withdraw()
        w.title("Connect phone")
        w.iconbitmap(os.path.join(self.phone.folder, "icons", "app.ico"))
        w.resizable(False, False)
        w.configure(bg=colors["bg"])
        w.protocol("WM_DELETE_WINDOW", self.close)
        w.bind("<Escape>", lambda _: self.close())
        self.watch(w)
        w.update_idletasks()
        dark = ctypes.c_int(colors["bg"] != "#FFFFFF")
        frame = self.popup.frame_of(w)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(wintypes.HWND(frame), 20, ctypes.byref(dark), 4)
        w.geometry(f"+{(w.winfo_screenwidth() - w.winfo_reqwidth()) // 2}+{(w.winfo_screenheight() - w.winfo_reqheight()) // 3}")
        w.deiconify()
        w.lift()
        w.focus_force()

    def close(self):
        self.window.destroy()
        self.window = None

    def watch(self, window):
        """Keeps this window up to date for as long as it is open."""
        if self.window is window:
            self.draw()
            window.after(1000, self.watch, window)

    def do(self, action):
        action()
        self.since = time.time()
        self.draw()

    def draw(self):
        """Draws the window anew when something in it has changed."""
        phone = self.phone
        link = phone.link() if phone.on else None
        now = time.time()
        # The page rests while the phone is locked or shows something else, so a quiet phone is still a connected one.
        came = "now" if now - phone.seen < 15 else "before" if phone.seen else ""
        stuck = not came and now - self.since > SLOW
        state = (phone.on, link, came, stuck, phone.problem)
        if state != self.drawn:
            self.drawn = state
            for child in self.window.winfo_children():
                child.destroy()
            self.fill(link, came, stuck)

    def fill(self, link, came, stuck):
        px, c, f, phone = self.popup.px, self.c, self.popup.f, self.phone
        room = px(WIDTH - 2 * PAD)

        def label(text, font="body", color="text", above=8):
            tk.Label(self.window, text=text, font=f[font], fg=c[color], bg=c["bg"], wraplength=room, justify="left",
                     anchor="w", bd=0, padx=0, pady=0).pack(fill="x", padx=px(PAD), pady=(px(above), 0))

        def button(row, text, action, main=False):
            b = tk.Button(row, text=text, font=f["strong"], command=lambda: self.do(action), relief="flat", bd=0, padx=px(16), pady=px(7),
                          fg="#FFFFFF" if main else c["text"], bg="#15803D" if main else c["track"], cursor="hand2",
                          activeforeground="#FFFFFF" if main else c["text"], activebackground="#166534" if main else c["line"],
                          highlightthickness=px(2), highlightbackground=c["bg"], highlightcolor=c["text"])
            b.pack(side="left", padx=(0, px(8)))

        tk.Frame(self.window, bg=c["bg"], width=px(WIDTH), height=px(12)).pack()
        label("Work Glance on your phone", "project")
        row = tk.Frame(self.window, bg=c["bg"])
        if not phone.on:
            label(OFF)
            if phone.problem:
                label(phone.problem, color="red")
            button(row, "Turn on", phone.turn_on, main=True)
        else:
            if link:
                self.code(link).pack(anchor="w", padx=px(PAD), pady=(px(14), 0))
                if stuck:
                    label(STUCK, "strong", "amber", 10)
                else:
                    text = {"now": "✓  Your phone is connected.", "before": "✓  A phone has connected."}.get(came, "Waiting for your phone…")
                    label(text, "strong", "green" if came else "dim", 10)
                steps = tk.Frame(self.window, bg=c["bg"])
                steps.pack(anchor="w", padx=px(PAD), pady=(px(8), 0))
                for i, step in enumerate(STEPS):
                    for column, text in enumerate((f"{i + 1}.", step)):
                        tk.Label(steps, text=text, font=f["body"], fg=c["text"], bg=c["bg"], justify="left", bd=0, padx=0, pady=0,
                                 wraplength=room - px(18)).grid(row=i, column=column, sticky="nw", padx=(0, px(6)), pady=(0, px(3)))
            else:
                label("This PC is not on a network. Connect it to your Wi-Fi first.", color="red")
            label(CARE, "small", "dim", 12)
            button(row, "New code", phone.renew)
            button(row, "Turn off", phone.turn_off)
        row.pack(anchor="w", padx=px(PAD) - px(2), pady=(px(16), px(20)))

    def code(self, link):
        """Always dark on white with a clear edge: that is what cameras expect."""
        cell, edge = self.popup.px(5), 4
        side = cell * (qr.SIZE + 2 * edge)
        canvas = tk.Canvas(self.window, width=side, height=side, bg="#FFFFFF", highlightthickness=0, bd=0)
        for r, line in enumerate(qr.matrix(link)):
            for k, dark in enumerate(line):
                if dark:
                    x, y = (k + edge) * cell, (r + edge) * cell
                    canvas.create_rectangle(x, y, x + cell, y + cell, fill="#000000", width=0)
        return canvas
