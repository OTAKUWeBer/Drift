import sys
import platform
import logging

from core.config import cfg

# Only load windows specific libraries if on windows
if platform.system() == "Windows":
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

_original_exstyle = None

def get_console_window():
    """Gets the handle to the current console window."""
    if platform.system() != "Windows":
        return None
    return _kernel32.GetConsoleWindow()

def hide_window(logger=None):
    """
    Hides the console window deeply:
    1. SW_HIDE removes from taskbar and screen
    2. Strip WS_EX_APPWINDOW and add WS_EX_TOOLWINDOW to remove from Alt-Tab
    """
    global _original_exstyle
    if platform.system() != "Windows":
        if logger: logger.warning("Stealth mode only supported on Windows.")
        return
    
    hwnd = get_console_window()
    if hwnd:
        # Save original style so we can restore later
        _original_exstyle = _user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        
        # Strip from Alt-Tab: remove APPWINDOW, add TOOLWINDOW
        new_style = (_original_exstyle & ~WS_EX_APPWINDOW) | WS_EX_TOOLWINDOW
        _user32.SetWindowLongW(hwnd, GWL_EXSTYLE, new_style)
        
        # Hide from screen and taskbar
        win32gui.ShowWindow(hwnd, win32con.SW_HIDE)
        
        cfg.hidden = True
        if logger: logger.info("Window hidden.")

def show_window(logger=None):
    """Restores the console window and its original extended style."""
    global _original_exstyle
    if platform.system() != "Windows":
        return
        
    hwnd = get_console_window()
    if hwnd:
        # Restore original extended style (back into Alt-Tab)
        if _original_exstyle is not None:
            _user32.SetWindowLongW(hwnd, GWL_EXSTYLE, _original_exstyle)
        
        win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
        _user32.SetForegroundWindow(hwnd)
        
        cfg.hidden = False
        if logger: logger.info("Window shown.")

def toggle_window(logger=None):
    """Toggles window visibility."""
    if cfg.hidden:
        show_window(logger)
    else:
        hide_window(logger)

def set_disguise(title="svchost.exe", logger=None):
    """Changes the console window title to avoid detection by name-based monitors."""
    if platform.system() != "Windows":
        return
    _kernel32.SetConsoleTitleW(title)
    if logger: logger.info(f"Disguised window title as: {title}")

def setup_hotkeys(start_cb, stop_cb, logger=None):
    """Sets up global hotkeys for stealth control."""
    if platform.system() != "Windows":
        return
        
    try:
        # Ctrl+Shift+S -> Start
        keyboard.add_hotkey('ctrl+shift+s', lambda: start_cb(logger))
        if logger: logger.info("Registered hotkey: Ctrl+Shift+S (Start)")
        
        # Ctrl+Shift+Z -> Stop
        keyboard.add_hotkey('ctrl+shift+z', lambda: stop_cb(logger))
        if logger: logger.info("Registered hotkey: Ctrl+Shift+Z (Stop)")
        
        # Ctrl+Alt+H -> Toggle Window
        keyboard.add_hotkey('ctrl+alt+h', lambda: toggle_window(logger))
        if logger: logger.info("Registered hotkey: Ctrl+Alt+H (Toggle Window)")
        
    except Exception as e:
        if logger: logger.error(f"Failed to register hotkeys: {e}")

