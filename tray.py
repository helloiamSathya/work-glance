"""A Windows tray icon on a thread of its own. Clicks arrive on a queue."""
import ctypes
import os
import threading
from ctypes import wintypes

user32 = ctypes.WinDLL("user32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

CLASS = "WorkGlanceTray"
WM_DESTROY, WM_CLOSE, WM_LBUTTONUP, WM_RBUTTONUP = 0x02, 0x10, 0x202, 0x205
WM_ICON, WM_OPEN = 0x8001, 0x8002  # ours: a mouse event on the icon; a second launch
NIM_ADD, NIM_MODIFY, NIM_DELETE = 0, 1, 2
CHOICES = {1: ("open", "Open"), 2: ("phone", "Connect phone…"), 3: ("quit", "Quit")}

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)


class WNDCLASS(ctypes.Structure):
    _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON),
                ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HBRUSH),
                ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR)]


class NOTIFYICONDATA(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND), ("uID", wintypes.UINT),
                ("uFlags", wintypes.UINT), ("uCallbackMessage", wintypes.UINT), ("hIcon", wintypes.HICON),
                ("szTip", wintypes.WCHAR * 128), ("dwState", wintypes.DWORD), ("dwStateMask", wintypes.DWORD),
                ("szInfo", wintypes.WCHAR * 256), ("uVersion", wintypes.UINT), ("szInfoTitle", wintypes.WCHAR * 64),
                ("dwInfoFlags", wintypes.DWORD), ("guidItem", ctypes.c_byte * 16), ("hBalloonIcon", wintypes.HICON)]


user32.DefWindowProcW.restype = LRESULT
user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.CreateWindowExW.restype = wintypes.HWND
user32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD] + [ctypes.c_int] * 4 + [
    wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
user32.FindWindowW.restype = wintypes.HWND
user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.LoadImageW.restype = wintypes.HANDLE
user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
user32.CreatePopupMenu.restype = wintypes.HMENU
user32.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
user32.TrackPopupMenu.argtypes = [wintypes.HMENU, wintypes.UINT] + [ctypes.c_int] * 3 + [wintypes.HWND, wintypes.LPVOID]
user32.DestroyMenu.argtypes = [wintypes.HMENU]
user32.DestroyWindow.argtypes = [wintypes.HWND]
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATA)]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]


def open_running_copy():
    """Asks a copy that already runs to open its popup; False when none does."""
    other = user32.FindWindowW(CLASS, None)
    if other:
        user32.AllowSetForegroundWindow(-1)
        user32.PostMessageW(other, WM_OPEN, 0, 0)
    return bool(other)


class Tray(threading.Thread):
    def __init__(self, icons, events):
        super().__init__(daemon=True)
        self.icons, self.events = icons, events
        self.loaded = {}
        self.name_, self.tip = "idle", "Work Glance"
        self.hwnd = None
        self.start()

    def icon(self, name):
        if name not in self.loaded:
            size = user32.GetSystemMetrics(49)  # small icon width at this scale
            path = os.path.join(self.icons, name + ".ico")
            self.loaded[name] = user32.LoadImageW(None, path, 1, size, size, 0x10)
        return self.loaded[name]

    def notify(self, action):
        data = NOTIFYICONDATA(cbSize=ctypes.sizeof(NOTIFYICONDATA), hWnd=self.hwnd, uID=1, uFlags=7,
                              uCallbackMessage=WM_ICON, hIcon=self.icon(self.name_), szTip=self.tip[:127])
        return shell32.Shell_NotifyIconW(action, ctypes.byref(data))

    def show(self, name, tip):
        if (name, tip) != (self.name_, self.tip):
            self.name_, self.tip = name, tip
            if self.hwnd:
                self.notify(NIM_MODIFY)

    def stop(self):
        if self.hwnd:
            user32.PostMessageW(self.hwnd, WM_CLOSE, 0, 0)
            self.join(2)

    def menu(self):
        menu = user32.CreatePopupMenu()
        for number, (_, text) in CHOICES.items():
            user32.AppendMenuW(menu, 0, number, text)
        at = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(at))
        user32.SetForegroundWindow(self.hwnd)  # else the menu stays when you click away
        choice = user32.TrackPopupMenu(menu, 0x100 | 0x20, at.x, at.y, 0, self.hwnd, None)
        user32.DestroyMenu(menu)
        if choice:
            self.events.put(CHOICES[choice][0])

    def run(self):
        taskbar_created = user32.RegisterWindowMessageW("TaskbarCreated")

        def handle(hwnd, message, wparam, lparam):
            if message == WM_ICON and lparam == WM_LBUTTONUP:
                self.events.put("toggle")
            elif message == WM_ICON and lparam == WM_RBUTTONUP:
                self.menu()
            elif message == WM_OPEN:
                self.events.put("open")
            elif message == taskbar_created:  # Explorer restarted: its icons are gone
                self.notify(NIM_ADD)
            elif message == WM_CLOSE:
                self.notify(NIM_DELETE)
                user32.DestroyWindow(hwnd)
            elif message == WM_DESTROY:
                self.hwnd = None
                self.events.put("quit")  # however the icon went, the popup goes too
                user32.PostQuitMessage(0)
            else:
                return user32.DefWindowProcW(hwnd, message, wparam, lparam)
            return 0

        self.proc = WNDPROC(handle)  # kept, or Windows would call freed memory
        instance = kernel32.GetModuleHandleW(None)
        cls = WNDCLASS(lpfnWndProc=self.proc, hInstance=instance, lpszClassName=CLASS)
        user32.RegisterClassW(ctypes.byref(cls))
        self.hwnd = user32.CreateWindowExW(0, CLASS, "Work Glance", 0, 0, 0, 0, 0, None, None, instance, None)
        self.notify(NIM_ADD)
        message = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(message))
            user32.DispatchMessageW(ctypes.byref(message))
