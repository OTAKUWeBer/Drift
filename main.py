#!/usr/bin/env python3
import sys, threading, time, random, math, platform

try:
    import curses
except ImportError:
    try:
        import windows_curses as curses
        sys.modules['curses'] = curses
    except ImportError:
        print("pip install windows-curses"); sys.exit(1)

try:
    import pyautogui
    pyautogui.FAILSAFE = False
    pyautogui.PAUSE = 0
    HAS_GUI = True
except ImportError:
    HAS_GUI = False

cfg = {
    "mouse":    True,
    "clicks":   True,
    "keyboard": False,
    "winswitch":False,
    "speed":    1,
    "interval": 1,
}

SPEEDS    = [("Slow", 0.35), ("Normal", 1.0), ("Fast", 2.2), ("Frantic", 4.5)]
INTERVALS = [("Short", 6.0), ("Medium", 18.0), ("Long", 45.0), ("Random", 0.0)]

TOGGLES = ["mouse", "clicks", "keyboard", "winswitch"]
MENU    = ["mouse", "clicks", "keyboard", "winswitch", "speed", "interval", "__run__"]

stats      = dict(moves=0, clicks=0, keys=0, switches=0)
timers     = dict(click=0.0, key=0.0, switch=0.0)
start_time = None
running    = False
_stop      = threading.Event()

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
    name, val = INTERVALS[cfg["interval"]]
    if name == "Random": return random.uniform(5, 55)
    return max(1.0, val + random.gauss(0, val * 0.18))

def _countdown(key, secs):
    end = time.time() + secs
    while not _stop.is_set():
        rem = end - time.time()
        if rem <= 0: break
        timers[key] = rem
        time.sleep(0.08)
    timers[key] = 0.0

def _mouse_thread():
    while not _stop.is_set():
        sp = SPEEDS[cfg["speed"]][1]
        if cfg["mouse"] and HAS_GUI:
            try:
                W, H   = pyautogui.size()
                cx, cy = pyautogui.position()
                m = 80
                nx = int(max(m, min(W-m, random.gauss(W//2, W//4))))
                ny = int(max(m, min(H-m, random.gauss(H//2, H//4))))
                _human_move(cx, cy, nx, ny, sp)
                stats["moves"] += 1
                _stop.wait(random.uniform(0.3, 1.8) / sp)
            except: _stop.wait(0.5)
        else:
            _stop.wait(0.5)

def _click_thread():
    while not _stop.is_set():
        _countdown("click", _get_interval())
        if _stop.is_set(): break
        if cfg["clicks"] and HAS_GUI:
            try:
                if random.random() < 0.1: pyautogui.doubleClick()
                else: pyautogui.click()
                stats["clicks"] += 1
                time.sleep(random.uniform(0.05, 0.15))
            except: pass

def _key_thread():
    SAFE = ["ctrl", "shift", "alt", "ctrl", "ctrl"]
    while not _stop.is_set():
        _countdown("key", _get_interval() * 1.6)
        if _stop.is_set(): break
        if cfg["keyboard"] and HAS_GUI:
            try:
                k = random.choice(SAFE)
                pyautogui.keyDown(k); time.sleep(random.uniform(0.03, 0.09)); pyautogui.keyUp(k)
                stats["keys"] += 1
            except: pass

def _switch_thread():
    while not _stop.is_set():
        _countdown("switch", _get_interval() * 2.8)
        if _stop.is_set(): break
        if cfg["winswitch"] and HAS_GUI:
            try:
                if platform.system() == "Linux":
                    import subprocess
                    lines = subprocess.run(["wmctrl","-l"], capture_output=True, text=True).stdout.splitlines()
                    if lines:
                        subprocess.run(["wmctrl","-ia", random.choice(lines).split()[0]], capture_output=True)
                else:
                    pyautogui.hotkey("alt","tab")
                    time.sleep(random.uniform(0.3, 0.9))
                stats["switches"] += 1
            except: pass

def sim_start():
    global running, start_time
    _stop.clear()
    for k in stats: stats[k] = 0
    for k in timers: timers[k] = 0.0
    start_time = time.time()
    running = True
    for fn in (_mouse_thread, _click_thread, _key_thread, _switch_thread):
        threading.Thread(target=fn, daemon=True).start()

def sim_stop():
    global running
    _stop.set()
    running = False

P_DIM=1; P_HEAD=2; P_SEL=3; P_ON=4; P_OFF=5; P_VAL=6; P_WARN=7; P_BAR=8
P_BTN_GO=9; P_BTN_ST=10; P_BTN_S=11

def init_colors():
    curses.use_default_colors()
    bg = -1
    curses.init_pair(P_DIM,    curses.COLOR_BLUE,   bg)
    curses.init_pair(P_HEAD,   curses.COLOR_CYAN,   bg)
    curses.init_pair(P_SEL,    curses.COLOR_BLACK,  curses.COLOR_CYAN)
    curses.init_pair(P_ON,     curses.COLOR_GREEN,  bg)
    curses.init_pair(P_OFF,    curses.COLOR_RED,    bg)
    curses.init_pair(P_VAL,    curses.COLOR_YELLOW, bg)
    curses.init_pair(P_WARN,   curses.COLOR_RED,    bg)
    curses.init_pair(P_BAR,    curses.COLOR_CYAN,   bg)
    curses.init_pair(P_BTN_GO, curses.COLOR_BLACK,  curses.COLOR_GREEN)
    curses.init_pair(P_BTN_ST, curses.COLOR_WHITE,  curses.COLOR_RED)
    curses.init_pair(P_BTN_S,  curses.COLOR_BLACK,  curses.COLOR_YELLOW)

def put(scr, y, x, txt, pair=0, bold=False):
    H, W = scr.getmaxyx()
    if y < 0 or y >= H-1 or x < 0: return
    avail = max(0, W - x - 1)
    if not avail or not txt: return
    try: scr.addstr(y, x, txt[:avail], curses.color_pair(pair)|(curses.A_BOLD if bold else 0))
    except: pass

def hln(scr, y, x, n, pair=P_DIM):
    H, W = scr.getmaxyx()
    for i in range(min(n, max(0, W-x-1))):
        try: scr.addch(y, x+i, curses.ACS_HLINE, curses.color_pair(pair))
        except: pass

def draw_box(scr, y, x, h, bw, pair=P_DIM, title=""):
    H, W = scr.getmaxyx()
    if y<0 or x<0 or y+h>H or x+bw>W or h<2 or bw<2: return
    a = curses.color_pair(pair)
    for c,(ry,rx) in zip(
        [curses.ACS_ULCORNER,curses.ACS_URCORNER,curses.ACS_LLCORNER,curses.ACS_LRCORNER],
        [(y,x),(y,x+bw-1),(y+h-1,x),(y+h-1,x+bw-1)]
    ):
        try: scr.addch(ry, rx, c, a)
        except: pass
    hln(scr,y,x+1,bw-2,pair); hln(scr,y+h-1,x+1,bw-2,pair)
    for i in range(1,h-1):
        try: scr.addch(y+i,x,curses.ACS_VLINE,a)
        except: pass
        try: scr.addch(y+i,x+bw-1,curses.ACS_VLINE,a)
        except: pass
    if title:
        put(scr, y, x+max(1,(bw-len(title)-2)//2), f" {title} ", P_HEAD, bold=True)

def pbar(scr, y, x, width, val, maxv, pair):
    if width < 1: return
    filled = max(0, min(width, int(width * min(val,maxv) / max(maxv,1))))
    put(scr, y, x, "█"*filled + "░"*(width-filled), pair)

def elapsed_str():
    if start_time is None: return "--:--:--"
    e = int(time.time() - start_time)
    return f"{e//3600:02d}:{(e%3600)//60:02d}:{e%60:02d}"

def fmt_cd(key):
    t = timers.get(key, 0)
    return "now" if t <= 0 else f"~{int(t)+1}s"

def draw(scr, sel):
    scr.erase()
    H, W = scr.getmaxyx()

    # tiny terminal fallback
    if H < 10 or W < 38:
        put(scr, H//2, max(0,(W-20)//2), "[ resize terminal ]", P_DIM, bold=True)
        return

    # top bar
    try: scr.addstr(0, 0, " "*(W-1), curses.color_pair(P_SEL))
    except: pass
    if running:
        put(scr, 0, 1, " \u25cf ACTIVE ", P_BTN_GO, bold=True)
        et = f" {elapsed_str()} "
        put(scr, 0, W-len(et)-1, et, P_SEL, bold=True)
    else:
        put(scr, 0, 1, " \u25cb  IDLE  ", P_DIM, bold=True)

    side = W >= 70
    lw   = min(38, W//2 - 1) if side else min(W-4, 42)
    px, py = 1, 2

    # settings box
    ROWS = [
        ("Mouse Movement",   "mouse"),
        ("Click Simulation", "clicks"),
        ("Key Simulation",   "keyboard"),
        ("Window Switching", "winswitch"),
        ("Speed",            "speed"),
        ("Interval",         "interval"),
    ]
    ph = len(ROWS)*2 + 3
    draw_box(scr, py, px, ph, lw, P_DIM, " Settings ")

    for i, (label, key) in enumerate(ROWS):
        row = py + 2 + i*2
        if row >= H-3: break
        issel = (sel == i)
        if issel:
            try: scr.addstr(row, px+1, " "*(lw-2), curses.color_pair(P_SEL))
            except: pass
        arrow = " \u25b6 " if issel else "   "
        put(scr, row, px+1, arrow+label, P_SEL if issel else P_HEAD, bold=issel)

        if key in TOGGLES:
            on = cfg[key]
            bx = px+lw-6
            if issel:
                try: scr.addstr(row, bx-1, "      ", curses.color_pair(P_SEL))
                except: pass
            put(scr, row, bx, " ON " if on else " OFF", P_ON if on else P_OFF, bold=True)
        else:
            val = SPEEDS[cfg[key]][0] if key=="speed" else INTERVALS[cfg[key]][0]
            vx  = px+lw-len(val)-5
            if issel:
                try: scr.addstr(row, vx-1, " "*(len(val)+6), curses.color_pair(P_SEL))
                except: pass
            dp = P_SEL if issel else P_DIM
            put(scr, row, vx,          "\u25c4 ",          dp, bold=issel)
            put(scr, row, vx+2,         val,                P_SEL if issel else P_VAL, bold=True)
            put(scr, row, vx+2+len(val)," \u25ba",         dp, bold=issel)

    # start/stop button row
    btn_row = py + ph
    btn_sel = (sel == 6)
    if btn_row < H-2:
        lbl   = "  \u25a0  STOP  " if running else "  \u25b6  START "
        bpair = P_BTN_S if btn_sel else (P_BTN_ST if running else P_BTN_GO)
        if btn_sel:
            try: scr.addstr(btn_row, px+1, " "*(lw-2), curses.color_pair(P_BTN_S))
            except: pass
        bx = px + (lw-len(lbl))//2
        put(scr, btn_row, bx, lbl, bpair, bold=True)

    # live stats panel
    if side:
        rp_x, rp_y = px+lw+2, py
        rp_w = max(16, W-rp_x-1)
        rp_h = ph
    else:
        rp_x, rp_y = px, btn_row+2
        rp_w = lw
        rp_h = H - rp_y - 3

    if rp_h >= 6 and rp_w >= 14 and rp_y+rp_h <= H-1:
        draw_box(scr, rp_y, rp_x, rp_h, rp_w, P_DIM, " Activity ")
        SREPORT = [
            ("Mouse",   "moves",    "click"),
            ("Clicks",  "clicks",   "click"),
            ("Keys",    "keys",     "key"),
            ("Windows", "switches", "switch"),
        ]
        iw = rp_w-4
        for i, (label, sk, tk) in enumerate(SREPORT):
            r = rp_y+2+i*3
            if r+1 >= H-2 or r+1 >= rp_y+rp_h-1: break
            val = stats[sk]
            put(scr, r, rp_x+2, label, P_DIM)
            cs = str(val)
            put(scr, r, rp_x+rp_w-len(cs)-2, cs, P_VAL, bold=True)
            if running and sk != "moves":
                cd = fmt_cd(tk)
                put(scr, r, rp_x+rp_w-len(cs)-len(cd)-4, cd, P_DIM)
            if iw > 3:
                pbar(scr, r+1, rp_x+2, iw, min(val,50), 50, P_ON if running else P_DIM)
        ur = rp_y+2+len(SREPORT)*3
        if ur < rp_y+rp_h-1 and ur < H-2:
            put(scr, ur, rp_x+2, "Uptime", P_DIM)
            et = elapsed_str()
            put(scr, ur, rp_x+rp_w-len(et)-2, et, P_HEAD, bold=True)

    # hints bar
    hr = H-2
    hln(scr, hr, 0, W, P_DIM)
    hints = [(" \u2191\u2193 ","nav"),('" \u2190\u2192 "'"","change"),(" Spc ","toggle"),(" Ent ","run/stop"),(" Q ","quit")]
    # fix: build hints properly
    hints2 = [(" ^v ","nav"),(" <> ","change"),(" Spc ","toggle"),(" Ent ","run/stop"),(" Q ","quit")]
    x = 0
    for k, d in hints2:
        if x+len(k)+len(d)+3 >= W: break
        put(scr, hr+1, x, k, P_SEL, bold=True); x += len(k)
        put(scr, hr+1, x, f" {d}  ", P_DIM);    x += len(d)+3

    if not HAS_GUI:
        w2 = " ! pip install pyautogui "
        put(scr, hr-1, max(0,(W-len(w2))//2), w2, P_WARN, bold=True)

def handle(key, sel):
    n = len(MENU)
    if key in (curses.KEY_UP, ord('k')):
        sel = (sel-1) % n
    elif key in (curses.KEY_DOWN, ord('j')):
        sel = (sel+1) % n
    elif key in (curses.KEY_LEFT, ord('h'), curses.KEY_RIGHT, ord('l')):
        fwd = key in (curses.KEY_RIGHT, ord('l'))
        item = MENU[sel]
        if item in TOGGLES:      cfg[item] = not cfg[item]
        elif item == "speed":    cfg["speed"]    = (cfg["speed"]    + (1 if fwd else -1)) % len(SPEEDS)
        elif item == "interval": cfg["interval"] = (cfg["interval"] + (1 if fwd else -1)) % len(INTERVALS)
        elif item == "__run__":
            if running: sim_stop()
            else: sim_start()
    elif key in (ord(' '), 10, 13, curses.KEY_ENTER):
        item = MENU[sel]
        if item in TOGGLES:      cfg[item] = not cfg[item]
        elif item == "__run__":
            if running: sim_stop()
            else: sim_start()
        elif item == "speed":    cfg["speed"]    = (cfg["speed"]    + 1) % len(SPEEDS)
        elif item == "interval": cfg["interval"] = (cfg["interval"] + 1) % len(INTERVALS)
    elif key in (curses.KEY_F9, ord('q'), ord('Q'), 27):
        if running: sim_stop()
        return sel, False
    return sel, True

def main(scr):
    curses.start_color()
    init_colors()
    curses.curs_set(0)
    scr.keypad(True)
    scr.timeout(80)
    sel = 0
    while True:
        draw(scr, sel)
        scr.refresh()
        key = scr.getch()
        if key == -1: continue
        sel, go = handle(key, sel)
        if not go: break

if __name__ == "__main__":
    try:
        curses.wrapper(main)
    except KeyboardInterrupt:
        if running: sim_stop()