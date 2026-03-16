import math

# --- Data Structures ---
SPEEDS       = [("Slow", 0.35), ("Normal", 1.0), ("Fast", 2.2), ("Frantic", 4.5)]
INTERVALS    = [("Short", 6.0), ("Medium", 18.0), ("Long", 45.0), ("Random", 0.0)]
CLICK_SPEEDS = [("Slow", 3.0), ("Normal", 1.0), ("Fast", 0.35), ("Rapid", 0.08)]
TOGGLES      = ["mouse", "clicks", "keyboard", "winswitch"]

# --- Global State ---
class Config:
    def __init__(self):
        # Settings
        self.mouse = True
        self.clicks = True
        self.keyboard = False
        self.winswitch = False
        self.speed = 1
        self.interval = 1
        self.click_speed = 1
        
        # State
        self.running = False
        self.hidden = False
        self.start_time = None
        
        # Stats
        self.stats = dict(moves=0, clicks=0, keys=0, switches=0)
        self.timers = dict(click=0.0, key=0.0, switch=0.0)

    def reset_stats(self):
        for k in self.stats:
            self.stats[k] = 0
        for k in self.timers:
            self.timers[k] = 0.0

cfg = Config()
