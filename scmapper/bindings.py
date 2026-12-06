"""Inputs, output targets, actions and the activation engine.

A binding maps a physical (or virtual) input to a list of actions:
    {"mode": "press"|"release"|"turbo", "target": "x:A",
     "turbo_dbl": False, "dbl_ms": 250, "turbo_ms": 80}
Targets are "type:id": x = Xbox, k = keyboard, m = mouse, s = special.
"""

# ------------------------------------------------------------------ inputs ---

BUTTON_INPUTS = ["A", "B", "X", "Y", "LB", "RB", "BACK", "START", "STEAM",
                 "LGRIP", "RGRIP", "LT_CLICK", "RT_CLICK",
                 "STICK_CLICK", "LPAD_CLICK", "RPAD_CLICK"]
DIRS = ("UP", "DOWN", "LEFT", "RIGHT")
DIR_INPUTS = [f"{src}_{d}" for src in ("STICK", "LPAD", "RPAD") for d in DIRS]
ALL_INPUTS = BUTTON_INPUTS + DIR_INPUTS

# --------------------------------------------------------------- targets ---

XBOX_TARGETS = ["A", "B", "X", "Y", "LB", "RB", "LS", "RS", "BACK", "START", "GUIDE",
                "DUP", "DDOWN", "DLEFT", "DRIGHT", "LT", "RT",
                "LS_UP", "LS_DOWN", "LS_LEFT", "LS_RIGHT",
                "RS_UP", "RS_DOWN", "RS_LEFT", "RS_RIGHT"]

# key id -> (virtual key, extended)
KEYS = {
    "ESC": (0x1B, False), "TAB": (0x09, False), "CAPS": (0x14, False),
    "LSHIFT": (0xA0, False), "RSHIFT": (0xA1, False), "LCTRL": (0xA2, False),
    "RCTRL": (0xA3, True), "LALT": (0xA4, False), "RALT": (0xA5, True),
    "SPACE": (0x20, False), "ENTER": (0x0D, False), "BACKSPACE": (0x08, False),
    "GRAVE": (0xC0, False), "MINUS": (0xBD, False), "EQUALS": (0xBB, False),
    "LBRACKET": (0xDB, False), "RBRACKET": (0xDD, False), "BACKSLASH": (0xDC, False),
    "SEMICOLON": (0xBA, False), "QUOTE": (0xDE, False), "COMMA": (0xBC, False),
    "PERIOD": (0xBE, False), "SLASH": (0xBF, False),
    "UP": (0x26, True), "DOWN": (0x28, True), "LEFT": (0x25, True), "RIGHT": (0x27, True),
    "INSERT": (0x2D, True), "DELETE": (0x2E, True), "HOME": (0x24, True),
    "END": (0x23, True), "PGUP": (0x21, True), "PGDN": (0x22, True),
}
for _c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
    KEYS[_c] = (ord(_c), False)
for _i in range(1, 13):
    KEYS[f"F{_i}"] = (0x6F + _i, False)

KEY_LABELS = {"ESC": "Esc", "TAB": "Tab", "CAPS": "Caps", "LSHIFT": "Shift", "RSHIFT": "Shift",
              "LCTRL": "Ctrl", "RCTRL": "Ctrl", "LALT": "Alt", "RALT": "Alt", "SPACE": "Space",
              "ENTER": "Enter", "BACKSPACE": "⌫", "GRAVE": "`", "MINUS": "-", "EQUALS": "=",
              "LBRACKET": "[", "RBRACKET": "]", "BACKSLASH": "\\", "SEMICOLON": ";",
              "QUOTE": "'", "COMMA": ",", "PERIOD": ".", "SLASH": "/", "UP": "↑",
              "DOWN": "↓", "LEFT": "←", "RIGHT": "→", "INSERT": "Ins", "DELETE": "Del",
              "HOME": "Home", "END": "End", "PGUP": "PgUp", "PGDN": "PgDn"}

# on-screen keyboard: rows of (key id, width units)
KEYBOARD_ROWS = [
    [("ESC", 1)] + [(f"F{i}", 1) for i in range(1, 13)],
    [("GRAVE", 1)] + [(c, 1) for c in "1234567890"] + [("MINUS", 1), ("EQUALS", 1), ("BACKSPACE", 2)],
    [("TAB", 1.5)] + [(c, 1) for c in "QWERTYUIOP"] + [("LBRACKET", 1), ("RBRACKET", 1), ("BACKSLASH", 1.5)],
    [("CAPS", 1.75)] + [(c, 1) for c in "ASDFGHJKL"] + [("SEMICOLON", 1), ("QUOTE", 1), ("ENTER", 2.25)],
    [("LSHIFT", 2.25)] + [(c, 1) for c in "ZXCVBNM"] + [("COMMA", 1), ("PERIOD", 1), ("SLASH", 1), ("RSHIFT", 2.75)],
    [("LCTRL", 1.5), ("LALT", 1.5), ("SPACE", 6), ("RALT", 1.5), ("RCTRL", 1.5),
     ("LEFT", 1), ("UP", 1), ("DOWN", 1), ("RIGHT", 1)],
    [("INSERT", 1.5), ("DELETE", 1.5), ("HOME", 1.5), ("END", 1.5), ("PGUP", 1.5), ("PGDN", 1.5)],
]

MOUSE_TARGETS = ["LEFT", "RIGHT", "MIDDLE", "X1", "X2", "WHEEL_UP", "WHEEL_DOWN"]
SPECIAL_TARGETS = ["power_off", "gyro_toggle", "profile_next", "profile_prev"]

MODES = ["press", "release", "turbo"]
TAP = 0.05  # s a "tap" stays active


def is_edge_target(target):
    """Targets that fire once per activation instead of being held."""
    return target.startswith("s:") or target in ("m:WHEEL_UP", "m:WHEEL_DOWN")


def new_action(target="", mode="press"):
    return {"mode": mode, "target": target, "turbo_dbl": False, "dbl_ms": 250, "turbo_ms": 80}


def normalize_action(a):
    """An action dict with exactly the current keys. The old "hold" mode (active after a
    delay) is gone: hold -> press, hold with turbo -> turbo."""
    b = new_action()
    b.update({k: a[k] for k in b if k in a})
    if b["mode"] == "hold":
        b["mode"] = "turbo" if a.get("turbo") else "press"
    if b["mode"] not in MODES:
        b["mode"] = "press"
    b["turbo_dbl"] = bool(b["turbo_dbl"])
    for k, lo, hi in (("dbl_ms", 100, 1000), ("turbo_ms", 20, 2000)):
        try:
            b[k] = max(lo, min(hi, int(round(float(b[k])))))
        except (TypeError, ValueError):
            b[k] = new_action()[k]
    return b


def default_bindings():
    b = {i: [] for i in ALL_INPUTS}
    simple = {"A": "x:A", "B": "x:B", "X": "x:X", "Y": "x:Y", "LB": "x:LB", "RB": "x:RB",
              "BACK": "x:BACK", "START": "x:START", "STEAM": "x:GUIDE",
              "STICK_CLICK": "x:LS", "RPAD_CLICK": "x:RS", "LGRIP": "x:LS", "RGRIP": "x:RS",
              "LPAD_UP": "x:DUP", "LPAD_DOWN": "x:DDOWN", "LPAD_LEFT": "x:DLEFT",
              "LPAD_RIGHT": "x:DRIGHT"}
    for inp, tgt in simple.items():
        b[inp] = [new_action(tgt)]
    return b


def default_combos():
    return [{"mod": "STEAM", "btn": "Y", "action": "power_off"}]


# ---------------------------------------------------------------- engine ---

def _pulse(t, period):
    period = max(0.02, period)
    return (t % period) < period / 2


class BindingEngine:
    """Turns input press states into active targets, per activation mode.

    press   — active while held, 1:1. With turbo_dbl, a double press (a quick tap, then a
              second press within dbl_ms) that is still held dbl_ms later turns to turbo
    release — a tap when the input is let go
    turbo   — pulses every turbo_ms while held
    """

    def __init__(self):
        self.st = {}        # input -> [pressed, t_press, t_release, t_previous_press]
        self.fired = set()  # edge-type actions currently on

    def reset(self):
        self.st.clear()
        self.fired.clear()

    def update(self, pressed, now, bindings):
        active, edges = set(), []
        for inp, actions in bindings.items():
            if not actions:
                continue
            p = bool(pressed.get(inp, False))
            st = self.st.setdefault(inp, [False, -1e9, -1e9, -1e9])
            if p and not st[0]:
                st[3], st[1] = st[1], now
            elif not p and st[0]:
                st[2] = now
            st[0] = p
            for i, a in enumerate(actions):
                tgt = a.get("target")
                if not tgt:
                    continue
                on = self._on(a, p, st, now)
                if is_edge_target(tgt):
                    key = (inp, i)
                    if on and key not in self.fired:
                        edges.append(tgt)
                    (self.fired.add if on else self.fired.discard)(key)
                elif on:
                    active.add(tgt)
        return active, edges

    @staticmethod
    def _on(a, p, st, now):
        mode = a.get("mode", "press")
        tp, tr, tprev = st[1], st[2], st[3]
        if mode == "press":
            if not p:
                return False
            if a.get("turbo_dbl"):
                w = a.get("dbl_ms", 250) / 1000.0
                # previous press was a quick tap, released less than w before this press
                double = tprev < tr < tp and tr - tprev < w and tp - tr < w
                if double and now - tp >= w:   # ...and the second press is being held
                    return _pulse(now - tp - w, a.get("turbo_ms", 80) / 1000.0)
            return True
        if mode == "release":
            return (not p) and tr > tp and now - tr < TAP
        if mode == "turbo":
            return p and _pulse(now - tp, a.get("turbo_ms", 80) / 1000.0)
        return False
