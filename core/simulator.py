import threading
import time
import random
import math
import platform
import logging

from core.config import cfg, SPEEDS, INTERVALS, CLICK_SPEEDS

# Set up try-except for GUI dependencies
try:
    import pyautogui
    pyautogui.FAILSAFE = False
    pyautogui.PAUSE = 0
    HAS_GUI = True
except ImportError:
    HAS_GUI = False

# Global events
_stop = threading.Event()

def _human_move(sx, sy, ex, ey, speed_mult):
    if not HAS_GUI: return
    dx, dy = ex - sx, ey - sy
    dist   = math.hypot(dx, dy) or 1
    perp   = (-dy / dist, dx / dist)
    curve  = random.uniform(-0.35, 0.35) * dist
    cp1x = sx + dx * 0.3 + perp[0] * curve + random.gauss(0, 8)
    cp1y = sy + dy * 0.3 + perp[1] * curve + random.gauss(0, 8)
    cp2x = sx + dx * 0.7 + perp[0] * curve * 0.5 + random.gauss(0, 8)
    cp2y = sy + dy * 0.7 + perp[1] * curve * 0.5 + random.gauss(0, 8)
    travel = max(0.06, min((0.18 + dist / 2800) / max(speed_mult, 0.1), 1.2))
    steps  = max(12, int(travel * 90))
    pause_at = random.randint(steps//3, steps*2//3) if random.random() < 0.25 else -1
    for i in range(steps + 1):
        if _stop.is_set(): return
        t = i / steps
        e = t * t * (3 - 2 * t)
        x = (1-e)**3*sx + 3*(1-e)**2*e*cp1x + 3*(1-e)*e**2*cp2x + e**3*ex
        y = (1-e)**3*sy + 3*(1-e)**2*e*cp1y + 3*(1-e)*e**2*cp2y + e**3*ey
        x += random.gauss(0, 0.25)
        y += random.gauss(0, 0.25)
        try: pyautogui.moveTo(int(x), int(y))
        except: return
        time.sleep(travel / steps)
        if i == pause_at:
            time.sleep(random.uniform(0.04, 0.18))

def _get_interval():
    name, val = INTERVALS[cfg.interval]
    if name == "Random": return random.uniform(5, 55)
    return max(1.0, val + random.gauss(0, val * 0.18))

def _countdown(key, secs):
    end = time.time() + secs
    while not _stop.is_set():
        rem = end - time.time()
        if rem <= 0: break
        cfg.timers[key] = rem
        time.sleep(0.08)
    cfg.timers[key] = 0.0

def _mouse_thread():
    while not _stop.is_set():
        sp = SPEEDS[cfg.speed][1]
        if cfg.mouse and HAS_GUI:
            try:
                W, H   = pyautogui.size()
                cx, cy = pyautogui.position()
                m = 80
                nx = int(max(m, min(W-m, random.gauss(W//2, W//4))))
                ny = int(max(m, min(H-m, random.gauss(H//2, H//4))))
                _human_move(cx, cy, nx, ny, sp)
                cfg.stats["moves"] += 1
                _stop.wait(random.uniform(0.3, 1.8) / sp)
            except: _stop.wait(0.5)
        else:
            _stop.wait(0.5)

def _click_thread():
    while not _stop.is_set():
        _countdown("click", _get_interval())
        if _stop.is_set(): break
        if cfg.clicks and HAS_GUI:
            try:
                # Click speed controls the pause after each click
                _, click_delay = CLICK_SPEEDS[cfg.click_speed]
                if random.random() < 0.1: pyautogui.doubleClick()
                else: pyautogui.click()
                cfg.stats["clicks"] += 1
                time.sleep(max(0.02, click_delay + random.uniform(-click_delay*0.3, click_delay*0.3)))
            except: pass

def _send_key_win32(vk_code):
    """Send a key press/release via Win32 SendInput — bypasses keyboard module hooks."""
    if platform.system() != "Windows":
        return False
    try:
        import ctypes
        import ctypes.wintypes

        KEYEVENTF_KEYUP = 0x0002
        INPUT_KEYBOARD  = 1

        class KEYBDINPUT(ctypes.Structure):
            _fields_ = [("wVk", ctypes.wintypes.WORD),
                        ("wScan", ctypes.wintypes.WORD),
                        ("dwFlags", ctypes.wintypes.DWORD),
                        ("time", ctypes.wintypes.DWORD),
                        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]

        class INPUT(ctypes.Structure):
            class _INPUT(ctypes.Union):
                _fields_ = [("ki", KEYBDINPUT)]
            _fields_ = [("type", ctypes.wintypes.DWORD), ("_input", _INPUT)]

        def press(vk):
            inp = INPUT(type=INPUT_KEYBOARD)
            inp._input.ki = KEYBDINPUT(wVk=vk, wScan=0, dwFlags=0, time=0, dwExtraInfo=None)
            ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))

        def release(vk):
            inp = INPUT(type=INPUT_KEYBOARD)
            inp._input.ki = KEYBDINPUT(wVk=vk, wScan=0, dwFlags=KEYEVENTF_KEYUP, time=0, dwExtraInfo=None)
            ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))

        press(vk_code)
        time.sleep(random.uniform(0.03, 0.09))
        release(vk_code)
        return True
    except:
        return False

def _key_thread():
    # VK codes for safe modifier keys (won't type visible characters)
    # 0x10=Shift, 0x11=Ctrl, 0x12=Alt, 0x14=CapsLock(tap), 0x90=NumLock(tap)
    SAFE_VK = [0x10, 0x11, 0x12, 0x10, 0x11]
    SAFE_NAMES = ["shift", "ctrl", "alt", "shift", "ctrl"]
    
    while not _stop.is_set():
        _countdown("key", _get_interval() * 1.6)
        if _stop.is_set(): break
        if cfg.keyboard and HAS_GUI:
            try:
                idx = random.randint(0, len(SAFE_VK) - 1)
                # Try Win32 SendInput first (works even with keyboard module hooks)
                if not _send_key_win32(SAFE_VK[idx]):
                    # Fallback to pyautogui
                    k = SAFE_NAMES[idx]
                    pyautogui.keyDown(k)
                    time.sleep(random.uniform(0.03, 0.09))
                    pyautogui.keyUp(k)
                cfg.stats["keys"] += 1
            except: pass

def _switch_thread():
    while not _stop.is_set():
        _countdown("switch", _get_interval() * 2.8)
        if _stop.is_set(): break
        if cfg.winswitch and HAS_GUI:
            try:
                if platform.system() == "Linux":
                    import subprocess
                    lines = subprocess.run(["wmctrl","-l"], capture_output=True, text=True).stdout.splitlines()
                    if lines:
                        subprocess.run(["wmctrl","-ia", random.choice(lines).split()[0]], capture_output=True)
                else:
                    pyautogui.hotkey("alt","tab")
                    time.sleep(random.uniform(0.3, 0.9))
                cfg.stats["switches"] += 1
            except: pass

def sim_start(logger=None):
    if cfg.running: return
    _stop.clear()
    cfg.reset_stats()
    cfg.start_time = time.time()
    cfg.running = True
    for fn in (_mouse_thread, _click_thread, _key_thread, _switch_thread):
        threading.Thread(target=fn, daemon=True).start()
    if logger:
        logger.info("Simulation started.")

def sim_stop(logger=None):
    if not cfg.running: return
    _stop.set()
    cfg.running = False
    if logger:
        logger.info("Simulation stopped.")
