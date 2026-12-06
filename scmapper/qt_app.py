"""Qt Quick (QML) front end: backend object for QML, tray, Steam watcher, economy mode.

Economy mode: when the window goes to the tray the whole QML engine is unloaded and
the 1 ms timer resolution is released; only the mapper threads, the tray icon and a
slow supervisor timer stay. Opening the window rebuilds the UI.
"""

import copy
import ctypes
import gc
import os
import subprocess
import sys
import time

import psutil
from PySide6.QtCore import (Property, QObject, QTimer, QUrl, Signal, Slot)
from PySide6.QtGui import QAction, QDesktopServices, QIcon
from PySide6.QtQml import QQmlApplicationEngine, QQmlPropertyMap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from . import APP_NAME, VERSION
from .bindings import (ALL_INPUTS, BUTTON_INPUTS, KEYS, MODES, MOUSE_TARGETS, SPECIAL_TARGETS,
                       XBOX_TARGETS, new_action, normalize_action)
from .config import CONFIG_DIR, PROFILE_DEFAULTS, AppConfig, Profile, safe_name
from .core import (XBOX_BITS, Ctx, Mapper, calibrate_gyro, calibrate_jitter, calibrate_rotation,
                   calibrate_stick_center, calibrate_stick_range)
from . import updater
from . import changelog
from .i18n import LANGS, T, set_language, text, tr

HERE = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(CONFIG_DIR, "sc-mapper.log")


def make_logger():
    """Device log in %APPDATA%\\SC Mapper\\sc-mapper.log (1 MB, one backup)."""
    import logging
    from logging.handlers import RotatingFileHandler
    lg = logging.getLogger("scmapper")
    if not lg.handlers:
        try:
            os.makedirs(CONFIG_DIR, exist_ok=True)
            h = RotatingFileHandler(LOG_PATH, maxBytes=1_000_000, backupCount=1, encoding="utf-8")
            h.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
            lg.addHandler(h)
            lg.setLevel(logging.INFO)
        except OSError:
            return lambda m: None
    return lg.info


def resource(*parts):
    base = getattr(sys, "_MEIPASS", os.path.dirname(HERE))
    return os.path.join(base, "assets", *parts)


def qml_dir():
    base = getattr(sys, "_MEIPASS", None)
    return os.path.join(base, "scmapper", "qml") if base else os.path.join(HERE, "qml")


# -------------------------------------------------------------- system bits ---

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def launch_command():
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --minimized'
    exe = sys.executable
    if exe.lower().endswith("python.exe"):
        exe = exe[:-10] + "pythonw.exe"
    return f'"{exe}" "{os.path.join(os.path.dirname(HERE), "SCMapper.pyw")}" --minimized'


def set_autostart(on):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            if on:
                winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, launch_command())
            else:
                try:
                    winreg.DeleteValue(k, APP_NAME)
                except FileNotFoundError:
                    pass
    except OSError:
        pass


def steam_running():
    for p in psutil.process_iter(["name"]):
        try:
            if (p.info["name"] or "").lower() == "steam.exe":
                return True
        except (psutil.Error, KeyError):
            pass
    return False


def timer_resolution(fine):
    try:
        if fine:
            ctypes.windll.winmm.timeBeginPeriod(1)
        else:
            ctypes.windll.winmm.timeEndPeriod(1)
    except Exception:
        pass


def keyboard_layout(u=29.0, gap=3.0, x0=10.0, y0=8.0):
    """[{id, x, y, w, h}] main block plus the nav cluster on the right."""
    keys = []
    row_y = [y0] + [y0 + u + 8 + i * (u + gap) for i in range(5)]

    def row(r, items, x=x0):
        for kid, w in items:
            if kid:
                keys.append({"id": kid, "x": x, "y": row_y[r], "w": w * u - gap, "h": u - 3})
            x += w * u
    row(0, [("ESC", 1), (None, 1)] + [(f"F{i}", 1) for i in range(1, 5)] + [(None, 0.5)]
        + [(f"F{i}", 1) for i in range(5, 9)] + [(None, 0.5)] + [(f"F{i}", 1) for i in range(9, 13)])
    row(1, [("GRAVE", 1)] + [(c, 1) for c in "1234567890"] + [("MINUS", 1), ("EQUALS", 1),
                                                              ("BACKSPACE", 2)])
    row(2, [("TAB", 1.5)] + [(c, 1) for c in "QWERTYUIOP"] + [("LBRACKET", 1), ("RBRACKET", 1),
                                                               ("BACKSLASH", 1.5)])
    row(3, [("CAPS", 1.75)] + [(c, 1) for c in "ASDFGHJKL"] + [("SEMICOLON", 1), ("QUOTE", 1),
                                                                ("ENTER", 2.25)])
    row(4, [("LSHIFT", 2.25)] + [(c, 1) for c in "ZXCVBNM"] + [("COMMA", 1), ("PERIOD", 1),
                                                                ("SLASH", 1), ("RSHIFT", 2.75)])
    row(5, [("LCTRL", 1.5), ("LALT", 1.5), ("SPACE", 9), ("RALT", 1.5), ("RCTRL", 1.5)])
    nx = x0 + 15.5 * u
    row(1, [("INSERT", 1), ("HOME", 1), ("PGUP", 1)], nx)
    row(2, [("DELETE", 1), ("END", 1), ("PGDN", 1)], nx)
    row(4, [(None, 1), ("UP", 1)], nx)
    row(5, [("LEFT", 1), ("DOWN", 1), ("RIGHT", 1)], nx)
    return keys


KEY_LABELS = {"ESC": "Esc", "TAB": "Tab", "CAPS": "Caps", "LSHIFT": "Shift", "RSHIFT": "Shift",
              "LCTRL": "Ctrl", "RCTRL": "Ctrl", "LALT": "Alt", "RALT": "Alt", "SPACE": "Space",
              "ENTER": "Enter", "BACKSPACE": "Backspace", "GRAVE": "`", "MINUS": "-", "EQUALS": "=",
              "LBRACKET": "[", "RBRACKET": "]", "BACKSLASH": "\\", "SEMICOLON": ";",
              "QUOTE": "'", "COMMA": ",", "PERIOD": ".", "SLASH": "/", "UP": "", "DOWN": "",
              "LEFT": "", "RIGHT": "", "INSERT": "Ins", "DELETE": "Del", "HOME": "Home",
              "END": "End", "PGUP": "PgUp", "PGDN": "PgDn"}


def monitor_hz():
    class DEVMODE(ctypes.Structure):
        _fields_ = [("dmDeviceName", ctypes.c_wchar * 32), ("dmSpecVersion", ctypes.c_ushort),
                    ("dmDriverVersion", ctypes.c_ushort), ("dmSize", ctypes.c_ushort),
                    ("dmDriverExtra", ctypes.c_ushort), ("dmFields", ctypes.c_ulong),
                    ("dmPositionX", ctypes.c_long), ("dmPositionY", ctypes.c_long),
                    ("dmDisplayOrientation", ctypes.c_ulong),
                    ("dmDisplayFixedOutput", ctypes.c_ulong), ("dmColor", ctypes.c_short),
                    ("dmDuplex", ctypes.c_short), ("dmYResolution", ctypes.c_short),
                    ("dmTTOption", ctypes.c_short), ("dmCollate", ctypes.c_short),
                    ("dmFormName", ctypes.c_wchar * 32), ("dmLogPixels", ctypes.c_ushort),
                    ("dmBitsPerPel", ctypes.c_ulong), ("dmPelsWidth", ctypes.c_ulong),
                    ("dmPelsHeight", ctypes.c_ulong), ("dmDisplayFlags", ctypes.c_ulong),
                    ("dmDisplayFrequency", ctypes.c_ulong)]
    dm = DEVMODE()
    dm.dmSize = ctypes.sizeof(DEVMODE)
    try:
        if ctypes.windll.user32.EnumDisplaySettingsW(None, -1, ctypes.byref(dm)):
            hz = int(dm.dmDisplayFrequency)
            if 30 <= hz <= 500:
                return hz
    except Exception:
        pass
    return 60


# ------------------------------------------------------------------ backend ---

class Backend(QObject):
    statusChanged = Signal()
    pairChanged = Signal()
    liveChanged = Signal()
    profilesChanged = Signal()
    calibChanged = Signal()
    updChanged = Signal()
    langChanged = Signal()

    def __init__(self, store, show_event=None):
        super().__init__()
        self.store = store
        set_language(store.app.language)
        self.ctx = Ctx(store.load_profile(store.app.active_profile), store.app)
        self.log = make_logger()
        self.log(f"--- {APP_NAME} {VERSION} started")
        self.mapper = Mapper(self.ctx, log=self.log)
        self.pair_ = ("idle", 0, False, False)
        self.show_event = show_event
        self.paused_ = False
        self.steam = False
        self.steam_checked = 0.0
        self.status_ = ("", "red")
        self.live_ = {}
        self.live_key = None
        self.capture = []
        self.engine = None
        self.window = None

        # settings exposed to QML as live property maps
        self.prof = QQmlPropertyMap(self)
        self.appcfg = QQmlPropertyMap(self)
        self.S = QQmlPropertyMap(self)
        self.fill_maps()
        self.prof.valueChanged.connect(self.prof_written)
        self.appcfg.valueChanged.connect(self.app_written)

        self.save_p = QTimer(self, singleShot=True, interval=500, timeout=self.do_save_p)
        self.save_a = QTimer(self, singleShot=True, interval=500, timeout=self.do_save_a)
        self.hz = monitor_hz()
        self.frame = QTimer(self, interval=max(2, int(1000 / self.hz)), timeout=self.push_live)
        self.supervisor = QTimer(self, interval=200, timeout=self.supervise)
        self.supervisor.start()
        self.tray = self.make_tray()

        self.upd = updater.Updater(log=self.log)
        self.upd_ = self.upd.snapshot()
        self.upd_auto = False
        self.upd_script = None
        if store.app.check_updates:
            QTimer.singleShot(5000, self.auto_check)

    # ---- maps
    def fill_maps(self):
        p = self.ctx.p
        for k in PROFILE_DEFAULTS:
            self.prof.insert(k, getattr(p, k))
        for f in AppConfig.__dataclass_fields__:
            self.appcfg.insert(f, getattr(self.ctx.a, f))
        for k in T:
            self.S.insert(k, text(k))

    def prof_written(self, key, value):
        cur = PROFILE_DEFAULTS.get(key)
        value = self.coerce(cur, value)
        setattr(self.ctx.p, key, value)
        if value != self.prof.value(key):
            self.prof.insert(key, value)
        self.save_p.start()

    def app_written(self, key, value):
        cur = getattr(AppConfig(), key, None)
        value = self.coerce(cur, value)
        setattr(self.ctx.a, key, value)
        if value != self.appcfg.value(key):
            self.appcfg.insert(key, value)
        if key == "language":
            set_language(value)
            self.fill_maps()
            self.tray_menu()
            self.langChanged.emit()
        elif key == "autostart":
            set_autostart(bool(value))
        self.save_a.start()

    @staticmethod
    def coerce(cur, value):
        if isinstance(cur, bool):
            return bool(value)
        if isinstance(cur, int):
            try:
                return int(round(float(value)))
            except (TypeError, ValueError):
                return cur
        if isinstance(cur, list):
            if hasattr(value, "toVariant"):     # a JS array arrives as QJSValue
                value = value.toVariant()
            try:
                return [str(x) for x in value]
            except TypeError:
                return list(cur)
        return value

    def do_save_p(self):
        self.store.save_profile(self.ctx.p)

    def do_save_a(self):
        self.ctx.a.save()

    def flush(self):
        if self.save_p.isActive():
            self.save_p.stop()
            self.do_save_p()
        if self.save_a.isActive():
            self.save_a.stop()
            self.do_save_a()

    @Property(QObject, constant=True)
    def profMap(self):
        return self.prof

    @Property(QObject, constant=True)
    def appMap(self):
        return self.appcfg

    @Property(QObject, constant=True)
    def strings(self):
        return self.S

    # ---- status
    @Property(str, notify=statusChanged)
    def status(self):
        return self.status_[0]

    @Property(str, notify=statusChanged)
    def statusColor(self):
        return self.status_[1]

    @Property(bool, notify=statusChanged)
    def paused(self):
        return self.paused_

    @Property(bool, notify=statusChanged)
    def connected(self):
        return bool(self.mapper.connected_slots())

    # ---- pairing
    @Property(str, notify=pairChanged)
    def pairState(self):
        return self.pair_[0]

    @Property(int, notify=pairChanged)
    def pairLeft(self):
        return self.pair_[1]

    @Property(bool, notify=pairChanged)
    def pairNormal(self):
        return self.pair_[2]

    @Property(bool, notify=pairChanged)
    def canPair(self):
        return self.pair_[3]

    @Slot()
    def startPairing(self):
        self.mapper.start_pairing()
        self.update_pair()

    @Slot()
    def cancelPairing(self):
        self.mapper.pair_finish("idle")
        self.update_pair()

    def update_pair(self):
        m = self.mapper
        m.pair_tick()
        st = (m.pair_state, m.pair_left(), m.pair_normal, m.running)
        if st != self.pair_:
            self.pair_ = st
            self.pairChanged.emit()

    @Property(str, constant=True)
    def version(self):
        return VERSION

    # ---- about: languages, changelog, updates, driver
    @Property("QVariantList", constant=True)
    def languages(self):
        return [{"value": c, "label": n} for c, n in LANGS]

    @Property("QVariantList", notify=langChanged)
    def changelog(self):
        return changelog.load(self.ctx.a.language)

    @Property(str, notify=updChanged)
    def updState(self):
        return self.upd_[0]

    @Property(str, notify=updChanged)
    def updLatest(self):
        return self.upd_[1]

    @Property(str, notify=updChanged)
    def updNotes(self):
        return self.upd_[2]

    @Property(int, notify=updChanged)
    def updProgress(self):
        return int(self.upd_[3] * 100)

    @Property(str, notify=updChanged)
    def updError(self):
        return self.upd_[4]

    @Property(bool, constant=True)
    def canSelfUpdate(self):
        return updater.frozen()

    @Property(bool, constant=True)
    def vigemInstalled(self):
        return updater.vigem_installed()

    @Property("QVariantMap", constant=True)
    def links(self):
        return {"repo": updater.REPO_URL, "releases": updater.RELEASES_URL,
                "vigem": updater.VIGEM_URL, "vigemDownload": updater.VIGEM_DOWNLOAD}

    @Slot(str)
    def openUrl(self, url):
        if url.startswith("https://github.com/"):
            QDesktopServices.openUrl(QUrl(url))

    @Slot()
    def openReleasePage(self):
        self.openUrl(self.upd.page)

    @Slot()
    def checkUpdates(self):
        self.upd_auto = False
        self.upd.check()
        self.poll_update()

    def auto_check(self):
        self.upd_auto = True
        self.upd.check()

    @Slot()
    def installUpdate(self):
        if not self.upd.install(self.update_ready):
            self.openReleasePage()
        self.poll_update()

    def update_ready(self, script):     # worker thread: the supervisor applies it
        self.upd_script = script

    def poll_update(self):
        snap = self.upd.snapshot()
        if snap != self.upd_:
            if snap[0] == "available" and self.upd_[0] != "available" and self.upd_auto:
                self.tray.showMessage(APP_NAME, tr("upd_tray").format(snap[1]),
                                      self.icons["green"], 8000)
            self.upd_ = snap
            self.updChanged.emit()
        if self.upd_script:
            script, self.upd_script = self.upd_script, None
            self.log("restarting to apply the update")
            updater.Updater.run_script(script)
            self.quit()

    # ---- live state
    @Property("QVariantMap", notify=liveChanged)
    def live(self):
        return self.live_

    def push_live(self):
        slots = self.mapper.connected_slots()
        v = slots[0].view if slots else {}
        key = (tuple(sorted(v.get("pressed", ()))), v.get("lpad"), v.get("rpad"), v.get("stick"),
               tuple((k, tuple(sorted(d))) for k, d in sorted(v.get("dirs", {}).items())),
               v.get("l_edge"), v.get("r_edge"), v.get("lt"), v.get("rt"),
               tuple(round(g) for g in v.get("gyro", (0, 0))), v.get("gyro_active"),
               v.get("xmask"), v.get("trig"), v.get("lout"), v.get("rout"))
        if key == self.live_key:
            return
        self.live_key = key
        mask = v.get("xmask", 0)
        self.live_ = {
            "pressed": sorted(v.get("pressed", ())),
            "lpad": list(v["lpad"]) if v.get("lpad") else None,
            "rpad": list(v["rpad"]) if v.get("rpad") else None,
            "stick": list(v.get("stick", (0, 0))),
            "dirs": {k: sorted(d) for k, d in v.get("dirs", {}).items()},
            "lEdge": bool(v.get("l_edge")), "rEdge": bool(v.get("r_edge")),
            "lt": v.get("lt", 0), "rt": v.get("rt", 0),
            "gyro": list(v.get("gyro", (0, 0))), "gyroActive": bool(v.get("gyro_active")),
            "xbox": [n for n, b in XBOX_BITS.items() if mask & b],
            "trig": list(v.get("trig", (0, 0))),
            "lout": list(v.get("lout", (0, 0))), "rout": list(v.get("rout", (0, 0))),
        }
        self.liveChanged.emit()

    # ---- static data for QML
    @Slot(str, result=str)
    def assetUrl(self, name):
        return QUrl.fromLocalFile(resource(*name.split("/"))).toString()

    @Slot(result="QVariantList")
    def keyboardLayout(self):
        return keyboard_layout()

    @Slot(str, result=str)
    def keyLabel(self, kid):
        return KEY_LABELS.get(kid, kid)

    @Slot(result="QVariantList")
    def buttonInputs(self):
        return BUTTON_INPUTS

    @Slot(result="QVariantList")
    def specialTargets(self):
        return SPECIAL_TARGETS

    @Slot(result="QVariantList")
    def mouseTargets(self):
        return MOUSE_TARGETS

    @Slot(result="QVariantList")
    def modes(self):
        return MODES

    @Slot(str, result=str)
    def targetLabel(self, t):
        if not t:
            return tr("choose_target")
        kind, _, tid = t.partition(":")
        if kind == "x":
            return "Xbox " + tr("x_" + tid)
        if kind == "k":
            return tr("kbd") + " " + (KEY_LABELS.get(tid) or {"UP": "↑", "DOWN": "↓", "LEFT": "←",
                                                             "RIGHT": "→"}.get(tid, tid))
        if kind == "m":
            return tr("mouse_" + tid)
        if kind == "s":
            return tr("sp_" + tid)
        return t

    # ---- bindings
    @Slot(str, result="QVariantList")
    def getActions(self, inp):
        return copy.deepcopy(self.ctx.p.bindings.get(inp, []))

    @Slot(str, "QVariantList")
    def setActions(self, inp, acts):
        clean = []
        for a in acts:
            clean.append(normalize_action(dict(a)))
        self.ctx.p.bindings[inp] = clean
        self.save_p.start()

    @Slot(str, str)
    def applyPreset(self, el, key):
        presets = {
            "xbox": {"UP": "x:DUP", "DOWN": "x:DDOWN", "LEFT": "x:DLEFT", "RIGHT": "x:DRIGHT"},
            "wasd": {"UP": "k:W", "DOWN": "k:S", "LEFT": "k:A", "RIGHT": "k:D"},
            "arrows": {"UP": "k:UP", "DOWN": "k:DOWN", "LEFT": "k:LEFT", "RIGHT": "k:RIGHT"},
            "clear": {}}[key]
        for d in ("UP", "DOWN", "LEFT", "RIGHT"):
            t = presets.get(d)
            self.ctx.p.bindings[f"{el}_{d}"] = [new_action(t)] if t else []
        if el != "STICK" and key != "clear":
            self.prof.insert(("l" if el == "LPAD" else "r") + "_arrows_on", True)
            setattr(self.ctx.p, ("l" if el == "LPAD" else "r") + "_arrows_on", True)
        self.save_p.start()

    @Slot(result="QVariantList")
    def getCombos(self):
        return copy.deepcopy(self.ctx.p.combos)

    @Slot("QVariantList")
    def setCombos(self, combos):
        self.ctx.p.combos = [dict(c) for c in combos]
        self.save_p.start()

    # ---- profiles
    @Property("QVariantList", notify=profilesChanged)
    def profiles(self):
        return self.store.list_profiles()

    @Property(str, notify=profilesChanged)
    def activeProfile(self):
        return self.ctx.p.name

    @Slot(str)
    def activateProfile(self, name):
        if name not in self.store.list_profiles() or name == self.ctx.p.name:
            return
        self.flush()
        self.ctx.p = self.store.load_profile(name)
        self.ctx.a.active_profile = name
        self.ctx.a.save()
        self.fill_maps()
        self.profilesChanged.emit()

    @Slot(str, result=bool)
    def newProfile(self, name):
        name = safe_name(name)
        if not name or name in self.store.list_profiles():
            return False
        self.store.save_profile(Profile(name))
        self.activateProfile(name)
        self.profilesChanged.emit()
        return True

    @Slot(str, str, result=bool)
    def duplicateProfile(self, src, name):
        name = safe_name(name)
        if not name or name in self.store.list_profiles():
            return False
        self.flush()
        self.store.save_profile(self.store.load_profile(src).copy(name))
        self.activateProfile(name)
        self.profilesChanged.emit()
        return True

    @Slot(str, str, result=bool)
    def renameProfile(self, old, name):
        name = safe_name(name)
        if not name or name in self.store.list_profiles():
            return False
        self.flush()
        new = self.store.rename_profile(old, name)
        if self.ctx.p.name == old:
            self.ctx.p.__dict__["name"] = new
        self.profilesChanged.emit()
        return True

    @Slot(str, result=bool)
    def deleteProfile(self, name):
        names = self.store.list_profiles()
        if len(names) <= 1:
            return False
        self.store.delete_profile(name)
        if self.ctx.p.name == name:
            self.activateProfile(self.store.list_profiles()[0])
        self.profilesChanged.emit()
        return True

    # ---- actions
    @Slot()
    def togglePause(self):
        self.paused_ = not self.paused_
        self.supervise()

    @Slot()
    def powerOff(self):
        self.mapper.power_off()

    @Slot(result=bool)
    def testHaptics(self):
        return self.mapper.test_haptics() > 0

    @Slot()
    def openConfigFolder(self):
        subprocess.Popen(["explorer", CONFIG_DIR])

    @Slot()
    def closeWindow(self):
        # deferred: the engine must not be deleted from inside its own window's handler
        QTimer.singleShot(0, self.hide_window if self.ctx.a.close_to_tray else self.quit)

    @Slot(int)
    def saveInspectorWidth(self, w):
        if w > 0 and w != self.ctx.a.inspector_w:
            self.ctx.a.inspector_w = int(w)
            self.appcfg.insert("inspector_w", int(w))
            self.save_a.start()

    # ---- calibration
    @Slot(result=bool)
    def captureBegin(self):
        slots = self.mapper.connected_slots()
        if not slots:
            return False
        self.cap_slot = slots[0]
        self.cap_slot.calib = {"l": [], "r": [], "stick": [], "gyro": []}
        return True

    @Slot()
    def captureEnd(self):
        sl = getattr(self, "cap_slot", None)
        if sl is not None and sl.calib is not None:
            self.capture.append(sl.calib)
            sl.calib = None

    @Slot()
    def captureReset(self):
        sl = getattr(self, "cap_slot", None)
        if sl is not None:
            sl.calib = None
        self.capture = []

    @Slot(str, result=str)
    def calibrate(self, kind):
        """kind: lpad / rpad / stick / jitter / gyro. Applies the result, returns a message."""
        res, self.capture = self.capture, []
        a = self.ctx.a

        def put(k, v):
            setattr(a, k, v)
            self.appcfg.insert(k, v)
        try:
            if kind in ("lpad", "rpad"):
                corr = calibrate_rotation(res[0][kind[0]])
                if corr is None:
                    return "!" + tr("err_rotation")
                put(f"{kind[0]}pad_rot", corr)
                msg = tr("rot_result").format(corr)
            elif kind == "stick":
                c = calibrate_stick_center(res[0]["stick"])
                if c is None:
                    return "!" + tr("err_stick_moved")
                rng = calibrate_stick_range(res[1]["stick"], *c)
                if rng is None:
                    return "!" + tr("err_stick_rim")
                put("stick_cx", c[0])
                put("stick_cy", c[1])
                put("stick_range", rng)
                msg = tr("stick_info").format(c[0], c[1], rng)
            elif kind == "jitter":
                samples = max(res[0]["l"], res[0]["r"], key=len)
                if samples:
                    t0 = samples[0][0]
                    samples = [s for s in samples if s[0] - t0 > 0.5]
                v = calibrate_jitter(samples, a.pad_smoothing_ms)
                if v is None:
                    return "!" + tr("err_no_touch")
                put("pad_jitter", v)
                msg = tr("jitter_result").format(v)
            elif kind == "gyro":
                out = calibrate_gyro(res[0]["gyro"], res[1]["gyro"], res[2]["gyro"])
                if isinstance(out, str):
                    return "!" + tr(out)
                for k, v in out.items():
                    put(k, v)
                msg = tr("done")
            else:
                return "!?"
        except (IndexError, KeyError):
            return "!" + tr("need_controller")
        a.save()
        self.calibChanged.emit()
        return msg

    # ---- supervisor
    def supervise(self):
        try:
            while True:
                ev = self.ctx.events.get_nowait()
                if ev[0] == "profile":
                    names = self.store.list_profiles()
                    if self.ctx.p.name in names and len(names) > 1:
                        i = (names.index(self.ctx.p.name) + ev[1]) % len(names)
                        self.activateProfile(names[i])
        except Exception:
            pass
        if self.show_event and ctypes.windll.kernel32.WaitForSingleObject(self.show_event, 0) == 0:
            self.show_window()
        now = time.time()
        if now - self.steam_checked > 2:
            self.steam_checked = now
            self.steam = steam_running()
        should = not self.paused_ and (self.ctx.a.steam_mode == "always" or not self.steam)
        if should and not self.mapper.running:
            self.log("mapper start")
            self.mapper.start()
        elif not should and self.mapper.running:
            self.log("mapper stop: " + ("paused" if self.paused_ else "Steam is running"))
            self.mapper.stop()
        self.update_pair()
        self.poll_update()
        slots = self.mapper.connected_slots()
        if self.paused_:
            st = (tr("st_paused"), "blue")
        elif not should:
            st = (tr("st_steam"), "blue")
        elif slots:
            names = ", ".join(tr(s.label.split(" ")[0]) + " " + s.label.split(" ", 1)[1]
                              for s in slots)
            st = (tr("st_running").format(names), "green")
        elif self.mapper.no_device:
            st = (tr("st_no_dongle"), "red")
        else:
            st = (tr("st_waiting"), "red")
        if st != self.status_:
            self.status_ = st
            self.statusChanged.emit()
            self.tray.setIcon(self.icons[st[1]])
            self.tray.setToolTip(f"{APP_NAME}: {st[0]}")
            self.tray_menu()

    # ---- tray
    def make_tray(self):
        self.icons = {c: QIcon(resource(f"tray_{c}.png")) for c in ("green", "blue", "red")}
        tray = QSystemTrayIcon(self.icons["red"])
        tray.activated.connect(lambda r: self.show_window()
                               if r in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick) else None)
        self.tray = tray
        self.tray_menu()
        tray.show()
        return tray

    def tray_menu(self):
        m = QMenu()
        for text, fn in ((tr("tray_show"), self.show_window),
                         (tr("tray_resume") if self.paused_ else tr("tray_pause"), self.togglePause),
                         (tr("tray_power_off"), self.powerOff), (None, None),
                         (tr("tray_quit"), self.quit)):
            if text is None:
                m.addSeparator()
                continue
            act = QAction(text, m)
            act.triggered.connect(fn)
            m.addAction(act)
        self._menu = m
        self.tray.setContextMenu(m)

    # ---- window lifecycle (economy mode)
    def show_window(self):
        if self.engine is None:
            self.engine = QQmlApplicationEngine()
            self.engine.addImportPath(qml_dir())
            ctx = self.engine.rootContext()
            ctx.setContextProperty("backend", self)
            ctx.setContextProperty("prof", self.prof)
            ctx.setContextProperty("appcfg", self.appcfg)
            ctx.setContextProperty("S", self.S)
            self.engine.load(QUrl.fromLocalFile(os.path.join(qml_dir(), "Main.qml")))
            roots = self.engine.rootObjects()
            if not roots:
                raise RuntimeError("QML failed to load")
            self.window = roots[0]
            self.window.setIcon(QIcon(resource("app.ico")))
        timer_resolution(True)
        self.live_key = None
        self.push_live()
        self.frame.start()
        self.window.show()
        self.window.raise_()
        self.window.requestActivate()

    def hide_window(self):
        self.frame.stop()
        timer_resolution(False)
        if self.window is not None:
            self.window.hide()
        if self.engine is not None:
            self.engine.deleteLater()
            self.engine = None
            self.window = None
            QTimer.singleShot(200, gc.collect)

    def quit(self):
        self.flush()
        self.frame.stop()
        self.mapper.stop()
        self.tray.hide()
        QApplication.instance().quit()


def run(store, start_hidden=False, show_event=None):
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    app = QApplication.instance() or QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName(APP_NAME)
    app.setWindowIcon(QIcon(resource("app.ico")))
    backend = Backend(store, show_event)
    if not start_hidden:
        backend.show_window()
    return app.exec()
