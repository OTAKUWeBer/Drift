"""
Curses-based terminal UI for the Stealth AFK Tool.
"""
import time
import platform
import sys

try:
    import curses
except ImportError:
    try:
        import windows_curses as curses
        sys.modules['curses'] = curses
    except ImportError:
        pass

from core.config import cfg, SPEEDS, INTERVALS, CLICK_SPEEDS, TOGGLES
from core.simulator import sim_start, sim_stop, HAS_GUI

MENU    = ["mouse", "clicks", "click_speed", "keyboard", "winswitch", "speed", "interval", "__run__"]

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
    if cfg.start_time is None: return "--:--:--"
    e = int(time.time() - cfg.start_time)
    return f"{e//3600:02d}:{(e%3600)//60:02d}:{e%60:02d}"

def fmt_cd(key):
    t = cfg.timers.get(key, 0)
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
    if cfg.running:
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
        ("Click Speed",      "click_speed"),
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
            on = getattr(cfg, key)
            bx = px+lw-6
            if issel:
                try: scr.addstr(row, bx-1, "      ", curses.color_pair(P_SEL))
                except: pass
            put(scr, row, bx, " ON " if on else " OFF", P_ON if on else P_OFF, bold=True)
        else:
            val_idx = getattr(cfg, key)
            if key == "speed":
                val = SPEEDS[val_idx][0]
            elif key == "click_speed":
                val = CLICK_SPEEDS[val_idx][0]
            else:
                val = INTERVALS[val_idx][0]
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
    btn_sel = (sel == len(ROWS))
    if btn_row < H-2:
        lbl   = "  \u25a0  STOP  " if cfg.running else "  \u25b6  START "
        bpair = P_BTN_S if btn_sel else (P_BTN_ST if cfg.running else P_BTN_GO)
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
            v_val = cfg.stats[sk]
            put(scr, r, rp_x+2, label, P_DIM)
            cs = str(v_val)
            put(scr, r, rp_x+rp_w-len(cs)-2, cs, P_VAL, bold=True)
            if cfg.running and sk != "moves":
                cd = fmt_cd(tk)
                put(scr, r, rp_x+rp_w-len(cs)-len(cd)-4, cd, P_DIM)
            if iw > 3:
                pbar(scr, r+1, rp_x+2, iw, min(v_val,50), 50, P_ON if cfg.running else P_DIM)
        ur = rp_y+2+len(SREPORT)*3
        if ur < rp_y+rp_h-1 and ur < H-2:
            put(scr, ur, rp_x+2, "Uptime", P_DIM)
            et = elapsed_str()
            put(scr, ur, rp_x+rp_w-len(et)-2, et, P_HEAD, bold=True)

    # hints bar
    hr = H-2
    hln(scr, hr, 0, W, P_DIM)

    # Bottom bar: navigation hints
    hints2 = [(" ^v ","nav"),(" <> ","change"),(" Spc ","toggle"),(" Ent ","run/stop"),(" Q ","quit")]
    x = 0
    for k, d in hints2:
        if x+len(k)+len(d)+3 >= W: break
        put(scr, hr+1, x, k, P_SEL, bold=True); x += len(k)
        put(scr, hr+1, x, f" {d}  ", P_DIM);    x += len(d)+3

    if not HAS_GUI:
        w2 = " ! pip install pyautogui "
        put(scr, hr-1, max(0,(W-len(w2))//2), w2, P_WARN, bold=True)

    # Stealth shortcuts — always show above the hints bar
    if platform.system() == "Windows":
        w3 = " Ctrl+Shift+S Start | Ctrl+Shift+Z Stop | Ctrl+Alt+H Hide "
        put(scr, hr, max(0,(W-len(w3))//2), w3, P_VAL, bold=False)

def handle(key, sel):
    n = len(MENU)
    if key in (curses.KEY_UP, ord('k')):
        sel = (sel-1) % n
    elif key in (curses.KEY_DOWN, ord('j')):
        sel = (sel+1) % n
    elif key in (curses.KEY_LEFT, ord('h'), curses.KEY_RIGHT, ord('l')):
        fwd = key in (curses.KEY_RIGHT, ord('l'))
        item = MENU[sel]
        if item in TOGGLES:
            val = getattr(cfg, item)
            setattr(cfg, item, not val)
        elif item == "speed":    
            cfg.speed = (cfg.speed + (1 if fwd else -1)) % len(SPEEDS)
        elif item == "interval": 
            cfg.interval = (cfg.interval + (1 if fwd else -1)) % len(INTERVALS)
        elif item == "click_speed":
            cfg.click_speed = (cfg.click_speed + (1 if fwd else -1)) % len(CLICK_SPEEDS)
        elif item == "__run__":
            if cfg.running: sim_stop()
            else: sim_start()
    elif key in (ord(' '), 10, 13, curses.KEY_ENTER):
        item = MENU[sel]
        if item in TOGGLES:      
            val = getattr(cfg, item)
            setattr(cfg, item, not val)
        elif item == "__run__":
            if cfg.running: sim_stop()
            else: sim_start()
        elif item == "speed":    
            cfg.speed = (cfg.speed + 1) % len(SPEEDS)
        elif item == "interval": 
            cfg.interval = (cfg.interval + 1) % len(INTERVALS)
        elif item == "click_speed":
            cfg.click_speed = (cfg.click_speed + 1) % len(CLICK_SPEEDS)
    elif key in (curses.KEY_F9, ord('q'), ord('Q'), 27):
        if cfg.running: sim_stop()
        return sel, False
    return sel, True

def gui_main(scr):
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
