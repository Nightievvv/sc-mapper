"""Profiles (per-game mapping) and app config (device calibration, app options).

Stored in %APPDATA%\\SC Mapper\\: app.json and profiles\\<name>.json.
"""

import copy
import json
import os
import re
import sys
from dataclasses import asdict, dataclass, field, fields

from .bindings import default_bindings, default_combos, new_action, normalize_action

CONFIG_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "SC Mapper")
PROFILES_DIR = os.path.join(CONFIG_DIR, "profiles")
APP_PATH = os.path.join(CONFIG_DIR, "app.json")
_SRC_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_EXE_DIR = os.path.dirname(os.path.abspath(sys.executable))
# old single-file version kept settings.json next to the scripts; the exe lives in dist\SCMapper
LEGACY_CANDIDATES = [os.path.join(_SRC_DIR, "settings.json"),
                     os.path.join(_EXE_DIR, "settings.json"),
                     os.path.join(_EXE_DIR, "..", "..", "settings.json")]
LEGACY_SETTINGS = next((p for p in LEGACY_CANDIDATES if os.path.exists(p)), LEGACY_CANDIDATES[0])


def _pad_defaults(prefix, mode, target, arrows):
    return {
        f"{prefix}_mode": mode,          # none | stick | trackball | hybrid | mouse
        f"{prefix}_target": target,      # lstick | rstick
        f"{prefix}_gain": 140, f"{prefix}_deadzone": 8,
        # trackjoy soft start: the touch point starts neutral, then catches up with the
        # absolute position by pos_catch % of finger travel and within pos_settle ms of stopping
        f"{prefix}_pos_soft": True, f"{prefix}_pos_catch": 50, f"{prefix}_pos_settle": 400,
        f"{prefix}_tb_sens": 25, f"{prefix}_tb_inertia": True, f"{prefix}_tb_friction": 350,
        f"{prefix}_edge_on": True, f"{prefix}_edge_zone": 30, f"{prefix}_edge_speed": 60,
        f"{prefix}_edge_delay": 150, f"{prefix}_edge_block": False,
        # trackball: a finger that stops (without lifting) drives the stick like a joystick
        f"{prefix}_stay_on": False, f"{prefix}_stay_delay": 150, f"{prefix}_stay_speed": 60,
        f"{prefix}_stay_deadzone": 15, f"{prefix}_stay_dir": "pos",   # pos | swipe
        f"{prefix}_mouse_sens": 20,
        # outer dead zone: the rim gives no extra signal, the rest is rescaled to 100%
        f"{prefix}_outer_dz": 0,
        # ignore a touch that lands on the rim and does not move (thumb brushing the pad)
        f"{prefix}_graze_on": True, f"{prefix}_graze_r": 85, f"{prefix}_graze_move": 4,
        f"{prefix}_arrows_on": arrows,   # directions act as 4 buttons
        f"{prefix}_arrows_act": "click",  # click | touch
        f"{prefix}_arrows_threshold": 20,
        f"{prefix}_diagonals": True,
    }


GYRO_ACT_LEGACY = {"always": [], "rpad": ["RPAD:ring"], "lpad": ["LPAD:ring"],
                   "lgrip": ["LGRIP"], "rgrip": ["RGRIP"]}

PROFILE_DEFAULTS = {
    **_pad_defaults("l", "none", "lstick", True),
    **_pad_defaults("r", "stick", "rstick", False),
    "stick_mode": "lstick",              # lstick | rstick | mouse | none
    "stick_deadzone": 6,
    "stick_mouse_sens": 30,
    "stick_arrows_threshold": 50,
    "stick_diagonals": True,
    # analog triggers: output reaches 100% at *_full % of travel (before the click)
    "lt_full": 85, "rt_full": 85, "lt_deadzone": 0, "rt_deadzone": 0,
    # trigger jitter filter (low-pass + hysteresis, like the trackpads)
    "lt_smooth_on": False, "rt_smooth_on": False, "lt_smooth_ms": 20, "rt_smooth_ms": 20,
    "lt_jitter": 2, "rt_jitter": 2,       # % of travel
    "haptic_on": True, "haptic_touch": 40, "haptic_move": 25, "haptic_step": 10,
    "haptic_edge": 50,
    "gyro_out": "off",                   # off | rstick | lstick | mouse
    "gyro_activate": "always",           # legacy, replaced by gyro_act
    # schema tags that switch the gyro on (any of them); empty = always on
    "gyro_act": [],
    "gyro_sens": 30, "gyro_vratio": 100, "gyro_accel": 0, "gyro_deadzone": 2,
    "gyro_smooth_ms": 20, "gyro_invert_y": False,
}


class Profile:
    """Attribute access over a dict of settings + bindings + combos."""

    def __init__(self, name="Default", data=None):
        object.__setattr__(self, "name", name)
        d = copy.deepcopy(PROFILE_DEFAULTS)
        d["bindings"] = default_bindings()
        d["combos"] = default_combos()
        for k, v in (data or {}).items():
            if k == "bindings" and isinstance(v, dict):
                for inp, acts in v.items():
                    if inp in d["bindings"] and isinstance(acts, list):
                        d["bindings"][inp] = [normalize_action(a) for a in acts
                                              if isinstance(a, dict)]
            elif k == "combos" and isinstance(v, list):
                d[k] = [c for c in v if isinstance(c, dict)]
            elif k in d:
                dv = d[k]
                try:
                    if isinstance(dv, bool):
                        d[k] = bool(v)
                    elif isinstance(dv, int):
                        d[k] = int(round(float(v)))
                    elif isinstance(dv, str):
                        d[k] = str(v)
                    elif isinstance(dv, list) and isinstance(v, list):
                        d[k] = [str(x) for x in v]
                except (TypeError, ValueError):
                    pass
        if data and "gyro_act" not in data and "gyro_activate" in data:
            d["gyro_act"] = GYRO_ACT_LEGACY.get(str(data["gyro_activate"]), [])
        object.__setattr__(self, "d", d)

    def __getattr__(self, k):
        try:
            return self.d[k]
        except KeyError:
            raise AttributeError(k)

    def __setattr__(self, k, v):
        self.d[k] = v

    def to_json(self):
        return copy.deepcopy(self.d)

    def copy(self, name):
        return Profile(name, self.to_json())


@dataclass
class AppConfig:
    language: str = "en"
    autostart: bool = False
    start_minimized: bool = False
    close_to_tray: bool = True
    steam_mode: str = "auto"         # auto (yield to Steam) | always
    check_updates: bool = True       # look for a new GitHub release at startup
    idle_off_min: int = 15           # power the controller off after N min without input; 0 = never
    active_profile: str = "Default"
    inspector_w: int = 600           # width of the Overview settings panel
    # device calibration
    lpad_rot: int = 0
    rpad_rot: int = 0
    stick_rot: int = 0
    stick_cx: int = 0
    stick_cy: int = 0
    stick_range: int = 100
    pad_smoothing_ms: int = 25
    pad_jitter: int = 350
    gyro_yaw_axis: int = 2
    gyro_yaw_sign: int = -1
    gyro_pitch_axis: int = 0
    gyro_pitch_sign: int = 1
    gyro_bias_x: int = 0
    gyro_bias_y: int = 0
    gyro_bias_z: int = 0

    def save(self):
        os.makedirs(CONFIG_DIR, exist_ok=True)
        _write_json(APP_PATH, asdict(self))

    @classmethod
    def from_dict(cls, data):
        a = cls()
        types = {f.name: f.type for f in fields(cls)}
        for k, v in (data or {}).items():
            if k in types:
                try:
                    v = int(round(float(v))) if types[k] is int else types[k](v)
                except (TypeError, ValueError):
                    continue
                setattr(a, k, v)
        return a


def _write_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def _read_json(path):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def safe_name(name):
    name = re.sub(r'[\\/:*?"<>|]+', "_", name).strip() or "Profile"
    return name[:60]


class Store:
    """Loads/saves the app config and profiles."""

    def __init__(self):
        os.makedirs(PROFILES_DIR, exist_ok=True)
        data = _read_json(APP_PATH)
        if data is None:
            self.app = AppConfig()
            legacy = _read_json(LEGACY_SETTINGS)
            if legacy:
                prof = migrate_legacy(legacy, self.app)
                self.save_profile(prof)
            self.app.save()
        else:
            self.app = AppConfig.from_dict(data)
        if not self.list_profiles():
            self.save_profile(Profile("Default"))
        if self.app.active_profile not in self.list_profiles():
            self.app.active_profile = self.list_profiles()[0]

    def list_profiles(self):
        out = []
        for fn in os.listdir(PROFILES_DIR):
            if fn.lower().endswith(".json"):
                out.append(fn[:-5])
        return sorted(out, key=str.lower)

    def path(self, name):
        return os.path.join(PROFILES_DIR, safe_name(name) + ".json")

    def load_profile(self, name):
        return Profile(name, _read_json(self.path(name)) or {})

    def save_profile(self, prof):
        _write_json(self.path(prof.name), prof.to_json())

    def delete_profile(self, name):
        try:
            os.remove(self.path(name))
        except OSError:
            pass

    def rename_profile(self, old, new):
        new = safe_name(new)
        os.replace(self.path(old), self.path(new))
        if self.app.active_profile == old:
            self.app.active_profile = new
            self.app.save()
        return new


def migrate_legacy(old, app):
    """settings.json from the old single-file version -> Profile + calibration."""
    if old.get("version", 1) < 2:
        return Profile("Default")
    p = Profile("Default")
    for k in ("r_mode", "r_gain", "r_deadzone", "r_tb_sens", "r_tb_inertia", "r_tb_friction",
              "r_edge_on", "r_edge_zone", "r_edge_speed", "r_edge_delay", "r_edge_block",
              "r_mouse_sens", "l_gain", "l_deadzone", "l_tb_sens", "l_tb_inertia",
              "l_tb_friction", "l_edge_on", "l_edge_zone", "l_edge_speed", "l_edge_delay",
              "l_edge_block", "l_mouse_sens", "stick_deadzone", "haptic_on", "haptic_touch",
              "haptic_move", "haptic_step", "haptic_edge", "gyro_out", "gyro_activate",
              "gyro_sens", "gyro_vratio", "gyro_accel", "gyro_deadzone", "gyro_smooth_ms",
              "gyro_invert_y"):
        if k in old:
            setattr(p, k, old[k])
    if old.get("left_swap"):
        p.l_mode = old.get("l_mode", "stick")
        p.l_arrows_on = False
        p.stick_mode = "none"
        p.stick_arrows_threshold = old.get("dpad_threshold", 30)
        p.stick_diagonals = old.get("dpad_diagonals", True)
        b = p.bindings
        for d, t in (("UP", "DUP"), ("DOWN", "DDOWN"), ("LEFT", "DLEFT"), ("RIGHT", "DRIGHT")):
            b[f"STICK_{d}"] = [new_action(f"x:{t}")]
            b[f"LPAD_{d}"] = []
        b["LPAD_CLICK"] = [new_action("x:LS")]
    else:
        p.l_arrows_act = old.get("dpad_mode", "click")
        if p.l_arrows_act == "touch":
            p.l_arrows_threshold = old.get("dpad_threshold", 30)
        p.l_diagonals = old.get("dpad_diagonals", True)
    legacy_names = {"A": "A", "B": "B", "X": "X", "Y": "Y", "LB": "LB", "RB": "RB", "LS": "LS",
                    "RS": "RS", "Back": "BACK", "Start": "START", "Guide": "GUIDE",
                    "D-pad ↑": "DUP", "D-pad ↓": "DDOWN", "D-pad ←": "DLEFT", "D-pad →": "DRIGHT"}

    def conv(name):
        if not name or name == "—":
            return None
        if name in legacy_names:
            return "x:" + legacy_names[name]
        if name.startswith("Клавиша "):
            return "k:" + name.split(" ", 1)[1].upper()
        return {"Мышь: левая": "m:LEFT", "Мышь: правая": "m:RIGHT",
                "Мышь: средняя": "m:MIDDLE"}.get(name)
    for inp, key in (("LGRIP", "left_grip"), ("RGRIP", "right_grip"),
                     ("LT_CLICK", "lt_click"), ("RT_CLICK", "rt_click")):
        if key in old:
            t = conv(old[key])
            p.bindings[inp] = [new_action(t)] if t else []
    if not old.get("steam_y_off", True):
        p.combos = []
    for k in ("lpad_rot", "rpad_rot", "stick_rot", "stick_cx", "stick_cy", "stick_range",
              "pad_smoothing_ms", "pad_jitter", "gyro_yaw_axis", "gyro_yaw_sign",
              "gyro_pitch_axis", "gyro_pitch_sign", "gyro_bias_x", "gyro_bias_y", "gyro_bias_z"):
        if k in old:
            setattr(app, k, int(round(float(old[k]))))
    return p
