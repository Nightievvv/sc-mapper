# SC Mapper

**Use the original Valve Steam Controller (2015) in any Windows game — without Steam.**

SC Mapper is a small tray app that talks to the Steam Controller directly over USB or through
its wireless dongle and turns it into a virtual **Xbox 360 gamepad** plus keyboard and mouse.
Games see a regular Xbox controller, so they work out of the box, even outside Steam (Game Pass,
Epic, emulators, anything with XInput).

Interface languages: English, Русский, Deutsch, Français, Español, Português, 简体中文.

![Trackpad settings](docs/screenshots/trackpad.png)

---

## Download and install

1. Install the **[ViGEmBus driver](https://github.com/nefarius/ViGEmBus/releases/latest)**
   (one time). SC Mapper creates the virtual gamepad through it. The app offers the download
   if the driver is missing, and Settings › About has a button for it too.
2. Download `SCMapper-vX.Y.Z-win64.zip` from the
   **[latest release](https://github.com/Nightievvv/sc-mapper/releases/latest)** and unpack it
   anywhere.
3. Run `SCMapper.exe`. Plug in the controller with a cable or the dongle and turn it on with
   the Steam button.

Updates install from inside the app: **Settings › About › Check for updates**. It can also check
on every start.

Requirements: Windows 10/11 x64, a Steam Controller (2015) with its USB dongle or a USB cable.

---

## Screenshots

| | |
|---|---|
| ![Gyro with activation buttons picked on a schema](docs/screenshots/gyro.png) | ![Button actions with double-press turbo](docs/screenshots/buttons.png) |
| **Gyro:** output, activation buttons, filtering | **Buttons:** several actions per input, double-press turbo |
| ![Button combinations](docs/screenshots/combos.png) | ![Calibration](docs/screenshots/calibration.png) |
| **Combos:** modifier + button runs an action | **Calibration:** pad rotation, stick, jitter, gyro |
| ![Settings and About](docs/screenshots/settings.png) | ![Trackpad modes](docs/screenshots/trackpad.png) |
| **Settings:** language, Steam, updates, ViGEmBus, changelog | **Trackpad:** modes, soft start, trackball, edge ring |

---

## Features

### Controller and connection
- Wired (USB) and wireless (dongle) controllers, several controllers at once.
- **Pairing** a controller to the dongle right from the app, without Steam.
- **Yields to Steam:** while Steam runs, SC Mapper steps aside and gives the controller back;
  it takes over again when Steam closes. Or let it work always.
- **Idle power-off** after N minutes without any input (buttons, triggers, pads, stick, gyro).
- **Turn the controller off** from the app, the tray or a combo (Steam + Y by default).

### Trackpads
Each trackpad has its own mode:

| Mode | What it does |
|---|---|
| **Joystick** | Finger position from the pad centre is the stick tilt. |
| **Trackball** | Swipes spin the stick like a trackball, with optional inertia after the finger lifts. |
| **Trackjoy** | Joystick and trackball together: swipes turn the camera, the finger position holds a steady turn. |
| **Mouse** | Moves the Windows cursor. |

Extra trackpad features:
- **Edge ring:** keeping the finger in the outer ring keeps the stick pushed. You set the ring
  width, speed and delay.
- **Finger hold:** in trackball mode, stop the finger without lifting it and the pad becomes a
  joystick in that direction. The farther from the centre, the faster it turns.
- **Trackjoy soft touch start:** the point where the finger lands counts as the centre, so a
  swipe that starts off-centre never jerks the camera the other way. The position then catches
  up with the real one, while moving and after the finger stops.
- **Edge settings:** an accidental-touch filter, so a thumb resting on Y doesn't trigger the
  right pad, and an outer dead zone. Output is rescaled so 100% is reached at the zone's inner
  edge.
- Dead zone, gain, jitter smoothing, rotation correction (the left pad sits at an angle).
- Clicks, D-pad directions (touch or click) and four direction zones on the pads, each
  bindable.
- Haptic feedback through the pads' actuators: touch, movement ticks and the edge ring.

### Buttons, triggers and stick
- Any input can be bound to any Xbox button or stick, keyboard key, mouse button or wheel, or a
  special action. Specials: power off, gyro toggle, next or previous profile.
- Several actions per input. Action modes:
  - **Press:** passes the button 1:1, hold included. Optional **double-press turbo**: press,
    release, then press and hold within the window, and the button pulses at the set speed.
  - **Release:** fires on release.
  - **Turbo:** pulses while held.
- Triggers: analog travel and the full-press "click" are separate inputs. Dead zone, full-press
  point and optional jitter smoothing.
- Stick: dead zone, centre and range calibration, rotation.
- **Combos:** a modifier plus a button runs an action, for example Steam + Y turns the
  controller off.

### Gyro
- Output to the right or left stick, or to the mouse.
- Sensitivity, vertical ratio, acceleration, dead zone, smoothing, Y inversion.
- **Activation buttons:** pick one or more on a controller schema (buttons, grips, pad touch or
  click, stick tilt, trigger travel or trigger click). Leave it empty and the gyro is always on.
- Guided calibration: rest, turn, tilt. It finds the axes, signs and drift.

### App
- **Profiles** for different games, switchable from a combo.
- A live schema of the controller and of what the game sees.
- **Calibration** wizards for pad rotation, stick centre and range, pad jitter, and gyro.
- **Economy mode:** in the tray the window is unloaded completely and only the mapping runs.
  That costs about 1% of one CPU core.
- Start with Windows, start minimized, close to tray.
- In-app updates from GitHub releases, changelog of the installed version.

---

## How it works under the hood

### Talking to the controller
The Steam Controller is a HID device (Valve VID `0x28DE`; PID `0x1102` wired, `0x1142` dongle).
SC Mapper opens its vendor interface with **hidapi**, one reader thread per interface. The
dongle exposes one interface per wireless slot.

When a controller connects, SC Mapper sends the same setup Steam and SDL send through HID
feature reports:
- Load the defaults.
- Switch off "lizard mode", the built-in keyboard and mouse emulation.
- Set the pad and gyro reporting options.
- Raise the controller's own sleep timer, so it only powers off when SC Mapper decides to.

Matching that setup exactly is what keeps the wireless link stable. A connect event on the
dongle is acknowledged with a "commit device" command, as SDL does. On exit the controller gets
lizard mode back.

Each input report (about 250 per second) carries:
- buttons;
- both triggers;
- the left pad or stick position (they share fields, told apart by a flag bit);
- the right pad;
- the gyro and accelerometer.

### Trackpad pipeline
Every pad sample goes through these stages:
1. **Reach stretch:** the app learns how far the finger actually gets on this unit's pad, so
   the edges reach 100%.
2. **Outer dead zone and rescale.**
3. **Rotation correction and clamping.**
4. **Filter:** a low-pass filter with hysteresis against sensor jitter.
5. **Grazing filter:** brief touches that start and stay at the rim are ignored.
6. **The mode:**
   - joystick: position, dead zone and gain;
   - trackball: velocity with friction-based inertia;
   - Trackjoy: soft-start position plus trackball;
   - mouse: relative cursor movement.
7. **Edge ring and finger hold** add their steady push on top. Transitions blend over about
   120 ms, so nothing jumps.

### Output
- **Xbox 360 pad:** a virtual XInput device through **ViGEmBus**, using the `vgamepad` Python
  binding. One virtual pad per physical controller.
- **Keyboard and mouse:** Windows `SendInput`, with scan codes, so games that read raw input
  see it too.
- **Haptics:** short pulses written to the pads' actuators with a feature report.

### Bindings engine
Every frame the engine turns raw state into logical inputs: buttons, pad zones, trigger travel
and click, stick directions. Each input runs its list of actions through a small state machine.
That handles press and release edges, double-press turbo timing, turbo pulses and combos.
Analog targets, sticks and triggers, are summed and clamped.

### App structure
| Path | Role |
|---|---|
| `SCMapper.pyw` | Entry point: single-instance mutex, driver check, starts the Qt app. |
| `scmapper/core.py` | Device threads, protocol, input processing, outputs. |
| `scmapper/bindings.py` | Binding model and engine (actions, turbo, combos). |
| `scmapper/config.py` | Profiles and app settings (JSON in `%APPDATA%\SC Mapper`). |
| `scmapper/qt_app.py` | Backend exposed to QML, tray icon, Steam watcher, economy mode. |
| `scmapper/qml/` | The UI (Qt Quick). |
| `scmapper/i18n.py`, `scmapper/locales/` | UI strings: English and Russian in code, other languages in JSON. |
| `scmapper/updater.py` | GitHub release check and in-place update. |
| `CHANGELOG.md`, `changelog/` | Release notes, bundled into the app (translations in `changelog/`). |

The UI is a separate Qt Quick engine that is created only while the window is open. Closing to
the tray destroys it, so only the mapping thread is left running.

**Steam detection:** `psutil` checks every two seconds for a running `steam.exe`.

**Updates:** the app reads `releases/latest` from the GitHub API and compares versions. It
downloads the `SCMapper-*-win64.zip` asset and unpacks it to a temp folder. A small script waits
for SC Mapper to exit, replaces the program files and starts it again. Settings and profiles
live in `%APPDATA%` and are untouched.

---

## Build from source

You need Windows 10/11 x64, **Python 3.13** and the ViGEmBus driver.

```powershell
git clone https://github.com/Nightievvv/sc-mapper.git
cd sc-mapper
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-build.txt
```

Run it from source, without a console window:

```powershell
.\start.cmd
```

Build the standalone app (`dist\SCMapper\SCMapper.exe`) and the release archive
(`dist\SCMapper-vX.Y.Z-win64.zip`):

```powershell
.\build.ps1
```

`build.ps1` runs PyInstaller, then removes the Qt modules the app doesn't use, which brings it
to about 110 MB.

### Adding a translation
Copy `scmapper/locales/de.json` to `scmapper/locales/<code>.json` and translate the values.
Keep `{}` placeholders and `\n` line breaks. Then add the language to `LANGS` in
`scmapper/i18n.py`. Missing keys fall back to English. A translated changelog goes in
`changelog/CHANGELOG.<code>.md`.

---

## License

[PolyForm Noncommercial 1.0.0](LICENSE.md). You may use, study, change and share SC Mapper for
any **noncommercial** purpose. Selling it, or using it commercially, is not allowed.

SC Mapper is not affiliated with Valve. "Steam" and "Steam Controller" are trademarks of Valve
Corporation. ViGEmBus is a separate project by Nefarius Software Solutions.
