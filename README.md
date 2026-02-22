# Cleaner Planner (Local Desktop App)

A simple local app for your cleaning business that keeps your schedule organized automatically.

## What it tracks
- Name
- Address
- Price
- Frequency (4, 6, or 8 weeks)
- Last clean date
- Next clean date (calculated for you)
- Notes

## How scheduling works
The app auto-calculates each customer's next clean from:
- `last clean date + frequency (4/6/8 weeks)`

Then it auto-sorts your customer list by urgency so you can clearly see who is next.

## Run locally (normal Python)
Requires Python 3.10+.

```bash
python3 app.py
```

## Test
```bash
python3 -m pytest -q
```

---

## Super simple packaging guide (for beginners)
If you want a real desktop app icon/exe and not a Python script window, use **PyInstaller**.

### 1) Open Terminal in this project folder
You should be in the same folder that has `app.py`.

### 2) Install PyInstaller
```bash
python3 -m pip install --upgrade pip
python3 -m pip install pyinstaller
```

### 3) Build the app (easy way: one-click script)
Use one of these scripts from this folder:

- **Linux/macOS:**
  ```bash
  ./build_app.sh
  ```
- **Windows:**
  double-click `build_app.bat` (or run it from Command Prompt)

These scripts auto-install/update PyInstaller and build the app for you.

### 4) Build manually (if you prefer)
```bash
pyinstaller --name cleaner-planner --onefile --windowed app.py
```

### 5) Find your packaged app
After build finishes:
- App/executable is in: `dist/`
- Temporary build files are in: `build/`

### 6) Run it
- **Linux**: run `./dist/cleaner-planner`
- **Windows**: run `dist\cleaner-planner.exe`
- **macOS**: run the binary in `dist/` (or I can help make a `.app` bundle next)

### 7) If Windows blocks it
If SmartScreen warns, click **More info** → **Run anyway**.

### 8) Rebuild after changes
Any time you edit code, run the same pyinstaller command again.

---

## Data location
Data is stored locally in `cleaner_planner.db` (same folder as `app.py`).

## Backup tip (important)
To back up your customers, copy this file somewhere safe:
- `cleaner_planner.db`

That one file is your business data.
