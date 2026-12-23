# Aurora RAM

**Aurora RAM** is a small desktop widget for Windows that shows your computer's memory in real time, with a modern "aurora glass" look.

![Aurora RAM screenshot](preview.png)

## What it does

Your computer's RAM is always busy: apps open, close, and cache data. Aurora RAM makes that activity easy to see at a glance, in a compact panel that sits on your desktop.

The app updates **every second** and shows:

- **RAM in use** — a large animated ring shows how much physical memory is used, in percent and in GB.
- **Committed memory** — how much memory Windows has promised to running apps.
- **Pagefile** — whether Windows' swap file is active and how full it is.
- **60-second history** — a small live graph so you can see if memory use is rising or falling.
- **Top processes** — the five programs that use the most memory right now.

## Design

- Frameless, rounded window with a glassy dark gradient.
- One quarter of your main screen by default (for example 960 × 540 on a 1920 × 1080 display).
- Drag it by the title bar, minimize or close it, and **pin** it to keep it on top of other windows.
- Custom app icon that shows correctly in the Windows taskbar.

## How to run

### Option 1 — Ready-to-run app

Run `Aurora RAM.exe` (or the `Aurora RAM.lnk` shortcut). No installation is needed.

### Option 2 — Run from source

Requires Python 3.11 or newer.

```bat
pip install -r requirements.txt
python main.py
```

Or double-click `run.bat`.

## Build the .exe

```bat
pip install pyinstaller
pyinstaller --noconfirm --clean "Aurora RAM.spec"
```

The finished app is in `dist\Aurora RAM.exe`.

## Project files

| File | What it contains |
|---|---|
| `main.py` | Starts the app, loads the icon |
| `window.py` | Main window, layout, background sampler, taskbar icon |
| `widgets.py` | Custom-drawn ring, cards, sparkline, process list, title bar |
| `metrics.py` | Reads memory data from Windows |
| `theme.py` | Colors, fonts and style helpers |
| `app.ico`, `app_icon_*.png` | App icon in several sizes |
| `preview.png` | Screenshot of the app |
| `requirements.txt` | Python packages needed to run from source |
| `run.bat` | Starts the app from source without a console window |
| `Aurora RAM.spec` | PyInstaller build configuration |

## Requirements

- Windows 10 or Windows 11
- Python 3.11+ (only for running from source)
- PySide6 and psutil
