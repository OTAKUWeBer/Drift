# Drift

A terminal-based activity simulator. Keeps your system looking alive while you step away — physics-based mouse movement, click simulation, optional keystrokes and window switching. Runs entirely in your terminal with a clean arrow-key UI.

Built for Windows stealth. Hides from taskbar, Alt-Tab, and monitor software on command.

---

## Install

```bash
pip install -r requirements.txt
```

**Windows** — `windows-curses`, `pywin32`, and `keyboard` are included in `requirements.txt` and install automatically.

**Linux** — install `wmctrl` if you want window switching:
```bash
sudo apt install wmctrl
```

---

## Run

```bash
python main.py
```

### Stealth Mode

Start completely hidden (no visible window):
```bash
python main.py --stealth
```

Disguise the console title (default is `svchost.exe`):
```bash
python main.py --disguise "Windows Update"
```

All CLI flags:
| Flag | Description |
|------|-------------|
| `--stealth` | Start hidden immediately |
| `--disguise "title"` | Set a fake console window title |
| `--no-mouse` | Disable mouse movement |
| `--no-clicks` | Disable click simulation |
| `--keyboard` | Enable random keystrokes |
| `--winswitch` | Enable Alt+Tab window switching |

---

## Controls

### In-App (Curses UI)

| Key | Action |
|-----|--------|
| `↑` `↓` | Navigate menu |
| `←` `→` | Change value |
| `Space` / `Enter` | Toggle / confirm |
| `Q` / `F9` / `Esc` | Quit |

Navigate down to the **START** button and press `Enter` or `Space` to begin. Press again to stop.

### Global Hotkeys (work even when hidden)

| Hotkey | Action |
|--------|--------|
| `Ctrl+Shift+S` | Start simulation |
| `Ctrl+Shift+Z` | Stop simulation |
| `Ctrl+Alt+H` | Hide / Show window |

These hotkeys are registered globally at startup and work regardless of which application is in focus — even when the console is completely hidden.

---

## Settings

**Mouse Movement** — Bezier-curved movement with natural acceleration and micro-jitter. Targets are biased toward the screen center like real usage. Occasional mid-movement pauses simulate hand hesitation.

**Click Simulation** — Left clicks at randomized intervals. Occasionally double-clicks.

**Key Simulation** — Presses safe modifier keys only (`Ctrl`, `Shift`, `Alt`). Won't type into or disrupt open windows.

**Window Switching** — Cycles through open windows via `Alt+Tab` (Windows/Mac) or `wmctrl` (Linux).

**Speed** — `Slow` → `Normal` → `Fast` → `Frantic`. Controls mouse movement pace.

**Interval** — `Short` → `Medium` → `Long` → `Random`. Controls time between clicks and keystrokes.

---

## How the movement works

Mouse movement follows a **cubic Bezier curve** with the control points offset perpendicular to the travel direction — the same arc your wrist naturally produces. Speed scales with distance (short moves are snappy, long moves take longer). A smoothstep ease function handles acceleration and deceleration. Gaussian noise adds micro-tremor throughout.

---

## Requirements

- Python 3.8+
- `pyautogui` — mouse/keyboard control
- `windows-curses` — Windows only, terminal UI
- `pywin32` — Windows only, window hiding via Win32 API
- `keyboard` — global hotkey registration

---

## Notes

- Use realistic intervals. The `Medium` or `Long` setting looks far more natural than `Short`.
- Keep work-related windows open so any window switching looks plausible.
- `Random` interval mode varies timing session to session — harder to fingerprint.
- This moves your actual mouse. If you need to use your computer, just stop it first.
- In stealth mode, use `Ctrl+Alt+H` to bring the window back if you need to change settings.