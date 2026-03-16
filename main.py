#!/usr/bin/env python3
import sys
import time
import argparse

try:
    import curses
except ImportError:
    try:
        import windows_curses as curses
        sys.modules['curses'] = curses
    except ImportError:
        print("pip install windows-curses"); sys.exit(1)

from core.config import cfg
from core.simulator import sim_start, sim_stop
from gui.ui import gui_main
from core.stealth import setup_hotkeys, set_disguise, hide_window

def main():
    parser = argparse.ArgumentParser(description="Stealth AFK Tool")
    parser.add_argument("--stealth", action="store_true", help="Start hidden immediately")
    parser.add_argument("--disguise", type=str, default="svchost.exe", help="Fake window title (Windows only)")
    parser.add_argument("--no-mouse", action="store_true", help="Disable mouse movement")
    parser.add_argument("--no-clicks", action="store_true", help="Disable mouse clicks")
    parser.add_argument("--keyboard", action="store_true", help="Enable random keystrokes")
    parser.add_argument("--winswitch", action="store_true", help="Enable Alt+Tab switching")
    
    args = parser.parse_args()

    # Apply configuration
    cfg.mouse = not args.no_mouse
    cfg.clicks = not args.no_clicks
    cfg.keyboard = args.keyboard
    cfg.winswitch = args.winswitch

    # Windows Stealth Modes
    set_disguise(args.disguise)
    setup_hotkeys(sim_start, sim_stop)
    
    if args.stealth:
        hide_window()

    # UI Loop
    try:
        curses.wrapper(gui_main)
    except KeyboardInterrupt:
        if cfg.running: sim_stop()
        sys.exit(0)

if __name__ == "__main__":
    main()