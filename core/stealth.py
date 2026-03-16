import sys
import platform
import logging

from core.config import cfg

# Only load windows specific libraries if on windows
_HAS_STEALTH = False
if platform.system() == "Windows":
    try:
        import ctypes
        import ctypes.wintypes
        import win32gui
        import win32con
        import keyboard

        # Extra constants for deep hiding
        GWL_EXSTYLE      = -20
        WS_EX_APPWINDOW  = 0x00040000
        WS_EX_TOOLWINDOW = 0x00000080

        _user32 = ctypes.windll.user32
        _kernel32 = ctypes.windll.kernel32
        _HAS_STEALTH = True
    except ImportError:
        pass

_original_exstyle = None

def get_console_window():
    """Gets the handle to the current console window."""
    if not _HAS_STEALTH:
        return None
    return _kernel32.GetConsoleWindow()

def hide_window(logger=None):
    """
    Hides the console window deeply:
    1. SW_HIDE removes from taskbar and screen
    2. Strip WS_EX_APPWINDOW and add WS_EX_TOOLWINDOW to remove from Alt-Tab
    """
    global _original_exstyle
    if not _HAS_STEALTH:
        return
    
    hwnd = get_console_window()
    if hwnd:
        _original_exstyle = _user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        new_style = (_original_exstyle & ~WS_EX_APPWINDOW) | WS_EX_TOOLWINDOW
        _user32.SetWindowLongW(hwnd, GWL_EXSTYLE, new_style)
        win32gui.ShowWindow(hwnd, win32con.SW_HIDE)
        cfg.hidden = True

def show_window(logger=None):
    """Restores the console window and its original extended style."""
    global _original_exstyle
    if not _HAS_STEALTH:
        return
        
    hwnd = get_console_window()
    if hwnd:
        if _original_exstyle is not None:
            _user32.SetWindowLongW(hwnd, GWL_EXSTYLE, _original_exstyle)
        win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
        _user32.SetForegroundWindow(hwnd)
        cfg.hidden = False

def toggle_window(logger=None):
    """Toggles window visibility."""
    if cfg.hidden:
        show_window(logger)
    else:
        hide_window(logger)

def set_disguise(title="svchost.exe", logger=None):
    """Changes the console window title to avoid detection by name-based monitors."""
    if not _HAS_STEALTH:
        return
    _kernel32.SetConsoleTitleW(title)

def setup_hotkeys(start_cb, stop_cb, logger=None):
    """Sets up global hotkeys for stealth control."""
    if not _HAS_STEALTH:
        return
        
    try:
        keyboard.add_hotkey('ctrl+shift+s', lambda: start_cb(logger))
        keyboard.add_hotkey('ctrl+shift+z', lambda: stop_cb(logger))
        keyboard.add_hotkey('ctrl+alt+h', lambda: toggle_window(logger))
    except Exception:
        pass
