"""Device I/O and the mapping pipeline.

Reads the Steam Controller (2015) over HID (wireless dongle or USB), turns off
its built-in mouse/keyboard emulation ("lizard mode") and drives a virtual
Xbox 360 pad through ViGEmBus. Protocol layout follows SDL's hidapi Steam driver.
"""

import collections
import ctypes
import math
import queue
import struct
import threading
import time
import traceback

import hid
import vgamepad as vg

from .bindings import KEYS, BindingEngine

X = vg.XUSB_BUTTON
_user32 = ctypes.windll.user32

# ----------------------------------------------------------- protocol bits ---

VALVE_VID = 0x28DE
PIDS = {0x1102: "USB", 0x1142: "dongle"}

B_RT_FULL, B_LT_FULL = 0x000001, 0x000002
B_RB, B_LB = 0x000004, 0x000008
B_Y, B_B, B_X, B_A = 0x000010, 0x000020, 0x000040, 0x000080
B_BACK, B_STEAM, B_START = 0x001000, 0x002000, 0x004000
B_LGRIP, B_RGRIP = 0x008000, 0x010000
B_LPAD_CLICK, B_RPAD_CLICK = 0x020000, 0x040000   # stick click also sets LPAD_CLICK
B_LPAD_TOUCH, B_RPAD_TOUCH = 0x080000, 0x100000
B_STICK_CLICK = 0x400000
B_LPAD_AND_STICK = 0x800000

PKT_STATE, PKT_WIRELESS, PKT_STATUS = 0x01, 0x03, 0x04
WL_DISCONNECTED, WL_ESTABLISHED, WL_NEWLY_PAIRED = 0x01, 0x02, 0x03   # wireless event, byte 4
DONGLE_COMMIT_DEVICE = 0xB3   # accept the linked controller (SDL sends it on every link)
DONGLE_ENABLE_PAIRING = 0xAD
PAIR_SECONDS = 60

def sleep_timeout_cmd(seconds):
    """Firmware setting 0x32: power off after this many seconds without input."""
    return [0x87, 0x03, 0x32, seconds & 0xFF, (seconds >> 8) & 0xFF]


# Init mirrors SDL's ResetSteamController (Valve's own code): load defaults, then only the
# settings it needs. Earlier versions also sent 0x2F (ENABLE_FAST_SCAN, mislabeled as raw
# joystick), a 0xFFFF sleep timeout and a 0x81 every 5 s - none of which Steam/SDL do, and
# the radio link kept dropping. Sleep timeout is kept but at a normal value.
FW_SLEEP_RUN, FW_SLEEP_DEFAULT = 3600, 900
LIZARD_OFF = [
    [0x8E, 0x00],  # load default settings
    [0x81],        # clear digital mappings (no keyboard/mouse emulation)
    # triplets: 0x31 packet version 2, 0x07/0x08 pads none, 0x18 smooth mouse off,
    # 0x30 IMU off, 0x32 sleep timeout
    [0x87, 0x12, 0x31, 0x02, 0x00, 0x07, 0x07, 0x00, 0x08, 0x07, 0x00, 0x18, 0x00, 0x00,
     0x30, 0x00, 0x00, 0x32, FW_SLEEP_RUN & 0xFF, FW_SLEEP_RUN >> 8],
]
LIZARD_ON = [[0x8E], [0x85], sleep_timeout_cmd(FW_SLEEP_DEFAULT)]
TURN_OFF = [0x9F, 0x04, 0x6F, 0x66, 0x66, 0x21]  # "off!"
GYRO_ON = [0x87, 0x03, 0x30, 0x1C, 0x00]
GYRO_OFF = [0x87, 0x03, 0x30, 0x00, 0x00]
GYRO_DPS = 2000.0 / 32768.0
HAPTIC_RIGHT, HAPTIC_LEFT = 0, 1
FULL = 32767.0
# starting guess for the trackpad edge; grows as the edge is touched. The pads were seen to
# reach the full range, and a low guess made every session start over-sensitive at the edge.
PAD_REACH0 = 0.95 * FULL

XBOX_BITS = {
    "A": X.XUSB_GAMEPAD_A, "B": X.XUSB_GAMEPAD_B, "X": X.XUSB_GAMEPAD_X, "Y": X.XUSB_GAMEPAD_Y,
    "LB": X.XUSB_GAMEPAD_LEFT_SHOULDER, "RB": X.XUSB_GAMEPAD_RIGHT_SHOULDER,
    "LS": X.XUSB_GAMEPAD_LEFT_THUMB, "RS": X.XUSB_GAMEPAD_RIGHT_THUMB,
    "BACK": X.XUSB_GAMEPAD_BACK, "START": X.XUSB_GAMEPAD_START, "GUIDE": X.XUSB_GAMEPAD_GUIDE,
    "DUP": X.XUSB_GAMEPAD_DPAD_UP, "DDOWN": X.XUSB_GAMEPAD_DPAD_DOWN,
    "DLEFT": X.XUSB_GAMEPAD_DPAD_LEFT, "DRIGHT": X.XUSB_GAMEPAD_DPAD_RIGHT,
}
MOUSE_BTN = {"LEFT": (0x0002, 0x0004, 0), "RIGHT": (0x0008, 0x0010, 0),
             "MIDDLE": (0x0020, 0x0040, 0), "X1": (0x0080, 0x0100, 1), "X2": (0x0080, 0x0100, 2)}


def send_feature(dev, payload):
    dev.send_feature_report([0x00] + payload + [0x00] * (64 - len(payload)))


def mouse_move(dx, dy):
    _user32.mouse_event(0x0001, int(dx), int(dy), 0, 0)


def key_event(key, down):
    vk, ext = KEYS[key]
    scan = _user32.MapVirtualKeyW(vk, 0)
    flags = 0x0008 | (0x0001 if ext else 0) | (0 if down else 0x0002)
    _user32.keybd_event(vk, scan, flags, 0)


def mouse_button(btn, down):
    d, u, data = MOUSE_BTN[btn]
    _user32.mouse_event(d if down else u, 0, 0, data, 0)


def mouse_wheel(up):
    _user32.mouse_event(0x0800, 0, 0, 120 if up else -120, 0)


def haptic_pulse(strength):
    amp = int(strength * 20)
    return [amp & 0xFF, amp >> 8, 0, 0, 1, 0]


# ------------------------------------------------------------------- math ---

def clamp16(v):
    return max(-32768, min(32767, int(round(v))))


def clamp_radial(x, y):
    m = math.hypot(x, y)
    if m > FULL:
        x, y = x * FULL / m, y * FULL / m
    return int(x), int(y)


def apply_deadzone(x, y, dz, gain=1.0):
    mag = math.hypot(x, y) / FULL
    if mag < dz or mag == 0:
        return 0.0, 0.0
    scale = min(1.0, (mag - dz) / (1.0 - dz) * gain) / mag
    return x * scale, y * scale


def trigger_curve(raw, deadzone_pct, full_pct):
    """Raw trigger 0..255 -> output 0..255: nothing below the dead zone, 100% from
    full_pct of travel on (the Steam Controller trigger hits its click detent early)."""
    lo = max(0.0, min(0.9, deadzone_pct / 100.0))
    hi = max(lo + 0.05, min(1.0, full_pct / 100.0))
    f = raw / 255.0
    if f <= lo:
        return 0
    return int(round(min(1.0, (f - lo) / (hi - lo)) * 255))


def rotate(x, y, deg):
    if not deg:
        return x, y
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return x * ca - y * sa, x * sa + y * ca


SIN_22 = math.sin(math.radians(22.5))


def directions(x, y, dz, diagonals):
    m = math.hypot(x, y)
    if m < dz * FULL or m == 0:
        return set()
    cx, cy = x / m, y / m
    if diagonals:
        out = set()
        if cy > SIN_22: out.add("UP")
        if cy < -SIN_22: out.add("DOWN")
        if cx > SIN_22: out.add("RIGHT")
        if cx < -SIN_22: out.add("LEFT")
        return out
    if abs(cx) >= abs(cy):
        return {"RIGHT" if cx > 0 else "LEFT"}
    return {"UP" if cy > 0 else "DOWN"}


# ------------------------------------------------------------ calibration ---

def calibrate_rotation(samples):
    pts = [(x, y) for _, x, y in samples]
    if len(pts) < 40:
        return None
    n = len(pts)
    mx = sum(p[0] for p in pts) / n
    my = sum(p[1] for p in pts) / n
    sxx = sum((p[0] - mx) ** 2 for p in pts) / n
    syy = sum((p[1] - my) ** 2 for p in pts) / n
    sxy = sum((p[0] - mx) * (p[1] - my) for p in pts) / n
    tr, det = sxx + syy, sxx * syy - sxy * sxy
    disc = math.sqrt(max(0.0, tr * tr / 4 - det))
    l1, l2 = tr / 2 + disc, tr / 2 - disc
    if l1 < (6000 ** 2) or l2 > l1 / 6:
        return None
    axis = math.degrees(0.5 * math.atan2(2 * sxy, sxx - syy))
    corr = 90.0 - axis
    while corr > 90:
        corr -= 180
    while corr <= -90:
        corr += 180
    return None if abs(corr) > 30 else int(round(corr))


def calibrate_stick_center(samples):
    pts = [(x, y) for _, x, y in samples]
    if len(pts) < 20:
        return None
    mx = sum(p[0] for p in pts) / len(pts)
    my = sum(p[1] for p in pts) / len(pts)
    if max(math.hypot(x - mx, y - my) for x, y in pts) > 4000:
        return None
    return int(round(mx)), int(round(my))


def calibrate_stick_range(samples, cx, cy):
    pts = [(x - cx, y - cy) for _, x, y in samples]
    rim = [(x, y) for x, y in pts if math.hypot(x, y) > 0.5 * FULL]
    if len(rim) < 40:
        return None
    octants = {int((math.atan2(y, x) + math.pi) / (math.pi / 4)) % 8 for x, y in rim}
    if len(octants) < 6:
        return None
    radii = sorted(math.hypot(x, y) for x, y in rim)
    return int(max(100, min(150, round(FULL / radii[int(len(radii) * 0.9)] * 100))))


def calibrate_jitter(samples, smoothing_ms):
    if len(samples) < 30:
        return None
    pf = PadFilter()
    c = type("C", (), {"smoothing_ms": smoothing_ms, "jitter": 0})()
    pts = [pf.update(True, x, y, t, c)[0] for t, x, y in samples][10:]
    mx = sum(p[0] for p in pts) / len(pts)
    my = sum(p[1] for p in pts) / len(pts)
    dev = sorted(math.hypot(p[0] - mx, p[1] - my) for p in pts)
    return int(max(50, min(2000, round(2.2 * dev[int(len(dev) * 0.98)] / 10) * 10)))


def calibrate_gyro(rest, turn, tilt):
    """Returns dict of app-config values, or an error key."""
    if len(rest) < 50:
        return "err_no_gyro"
    bias = [sum(r[k] for r in rest) / len(rest) for k in (1, 2, 3)]
    if max(abs(r[k + 1] - bias[k]) for r in rest for k in range(3)) > 600:
        return "err_gyro_moved"

    def integrate(rec):
        out = [0.0, 0.0, 0.0]
        for a, b in zip(rec, rec[1:]):
            dt = min(0.05, b[0] - a[0])
            for k in range(3):
                out[k] += (a[k + 1] - bias[k]) * dt * GYRO_DPS
        return out
    yi = integrate(turn)
    yaw = max(range(3), key=lambda k: abs(yi[k]))
    if abs(yi[yaw]) < 15:
        return "err_gyro_turn"
    pi_ = integrate(tilt)
    pitch = max((k for k in range(3) if k != yaw), key=lambda k: abs(pi_[k]))
    if abs(pi_[pitch]) < 10:
        return "err_gyro_tilt"
    return {"gyro_yaw_axis": yaw, "gyro_yaw_sign": 1 if yi[yaw] > 0 else -1,
            "gyro_pitch_axis": pitch, "gyro_pitch_sign": 1 if pi_[pitch] > 0 else -1,
            "gyro_bias_x": int(round(bias[0])), "gyro_bias_y": int(round(bias[1])),
            "gyro_bias_z": int(round(bias[2]))}


# ----------------------------------------------------------- pad pipeline ---

class PadCfg:
    """One trackpad's settings (prefix 'l' or 'r') in internal units."""

    def __init__(self, ctx, prefix):
        self.ctx, self.p = ctx, prefix

    def _g(self, name):
        return getattr(self.ctx.p, f"{self.p}_{name}")

    mode = property(lambda c: c._g("mode"))
    target = property(lambda c: c._g("target"))
    gain = property(lambda c: c._g("gain") / 100.0)
    deadzone = property(lambda c: c._g("deadzone") / 100.0)
    tb_sens = property(lambda c: c._g("tb_sens") / 5.0)
    tb_inertia = property(lambda c: c._g("tb_inertia"))
    tb_friction = property(lambda c: c._g("tb_friction") / 1000.0)
    edge_on = property(lambda c: c._g("edge_on"))
    edge_zone = property(lambda c: c._g("edge_zone") / 100.0)
    edge_speed = property(lambda c: c._g("edge_speed") / 100.0)
    edge_delay = property(lambda c: c._g("edge_delay") / 1000.0)
    edge_block = property(lambda c: c._g("edge_block"))
    pos_soft = property(lambda c: c._g("pos_soft"))
    pos_catch = property(lambda c: c._g("pos_catch") / 100.0)
    pos_settle = property(lambda c: c._g("pos_settle") / 1000.0)
    graze_on = property(lambda c: c._g("graze_on"))
    graze_r = property(lambda c: c._g("graze_r") / 100.0)
    graze_move = property(lambda c: c._g("graze_move") / 100.0)
    stay_on = property(lambda c: c._g("stay_on"))
    stay_delay = property(lambda c: c._g("stay_delay") / 1000.0)
    stay_speed = property(lambda c: c._g("stay_speed") / 100.0)
    stay_deadzone = property(lambda c: c._g("stay_deadzone") / 100.0)
    stay_dir = property(lambda c: c._g("stay_dir"))
    mouse_sens = property(lambda c: c._g("mouse_sens") / 1000.0)
    smoothing_ms = property(lambda c: c.ctx.a.pad_smoothing_ms)
    jitter = property(lambda c: c.ctx.a.pad_jitter)


class PadFilter:
    """Low-pass + hysteresis: a still finger gives a perfectly still output."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.f = self.anchor = self.t = None

    def update(self, touching, x, y, now, c):
        if not touching:
            self.reset()
            return None
        if self.f is None:
            self.f = self.anchor = (float(x), float(y))
        else:
            dt = max(0.0, min(0.1, now - self.t))
            tau = c.smoothing_ms / 1000.0
            a = 1.0 - math.exp(-dt / tau) if tau > 0 else 1.0
            self.f = (self.f[0] + (x - self.f[0]) * a, self.f[1] + (y - self.f[1]) * a)
            dx, dy = self.f[0] - self.anchor[0], self.f[1] - self.anchor[1]
            d = math.hypot(dx, dy)
            if d > c.jitter:
                k = (d - c.jitter) / d
                self.anchor = (self.anchor[0] + dx * k, self.anchor[1] + dy * k)
        self.t = now
        return self.f, self.anchor


class TriggerFilter:
    """PadFilter for one trigger axis (0..255): low-pass, then hysteresis so a trigger held
    still gives a perfectly still value. Full release / full press pass straight through."""

    def __init__(self):
        self.f = self.anchor = self.t = None

    def update(self, raw, now, on, smoothing_ms, jitter_pct):
        if not on or self.f is None or raw <= 0 or raw >= 255:
            self.f = self.anchor = float(raw) if on else None
            self.t = now
            return raw
        dt = max(0.0, min(0.1, now - self.t))
        self.t = now
        tau = smoothing_ms / 1000.0
        a = 1.0 - math.exp(-dt / tau) if tau > 0 else 1.0
        self.f += (raw - self.f) * a
        jitter = jitter_pct * 2.55
        d = self.f - self.anchor
        if abs(d) > jitter:
            self.anchor += d - math.copysign(jitter, d)
        return int(round(max(0.0, min(255.0, self.anchor))))


class Trackball:
    WINDOW = 0.06

    def __init__(self):
        self.hist = collections.deque()
        self.v = (0.0, 0.0)
        self.t = None

    def update(self, touching, x, y, now, c):
        dt = 0.0 if self.t is None else min(0.1, now - self.t)
        self.t = now
        if touching:
            self.hist.append((now, x, y))
            while len(self.hist) > 2 and now - self.hist[0][0] > self.WINDOW:
                self.hist.popleft()
            t0, x0, y0 = self.hist[0]
            span = now - t0
            self.v = ((x - x0) / span, (y - y0) / span) if span > 0.015 else (0.0, 0.0)
        else:
            self.hist.clear()
            if c.tb_inertia and dt > 0:
                k = math.exp(-dt / max(0.02, c.tb_friction))
                self.v = (self.v[0] * k, self.v[1] * k)
            else:
                self.v = (0.0, 0.0)
        g = c.tb_sens / 500000.0 * FULL
        ox, oy = self.v[0] * g, self.v[1] * g
        if math.hypot(ox, oy) < 0.03 * FULL:
            if not touching:
                self.v = (0.0, 0.0)
            return 0.0, 0.0
        return ox, oy


class PadProcessor:
    """Trackpad -> stick vector (or mouse movement), per PadCfg."""

    def __init__(self, cfg):
        self.c = cfg
        self.filter = PadFilter()
        self.trackball = Trackball()
        self.in_ring = False
        self.ring_since = None
        self.in_edge = False
        self.edge_started = False
        self.edge_lock = False
        self.last_mouse = None
        self.mouse_frac = [0.0, 0.0]
        self.edge_t0 = 0.0
        self.graze = None           # None: no touch | start point of a rim touch | False: real
        self.graze_out = False      # the ignored touch began in the outer dead zone
        # trackjoy: weight of the position part, faded in once the finger stays put
        # trackjoy soft start: offset subtracted from the position, shrinking to zero
        self.off, self.off_prev, self.off_still, self.off_t = None, None, None, 0.0
        self.outside = False        # set by the caller: finger is in the outer dead zone now
        self.hold = (0.0, 0.0)      # last trackball output before the ring took over
        # "stay": finger stopped after a swipe -> joystick from the finger position
        self.st_moved = False       # this touch has swiped (a resting thumb never triggers it)
        self.st_since = None        # when the finger stopped
        self.st_active = False
        self.st_t0 = 0.0            # crossfade start (into or out of stay)
        self.st_from = (0.0, 0.0)
        self.st_out = (0.0, 0.0)
        self.st_fading = False
        self.st_peak, self.st_peak_t = (0.0, 0.0), 0.0
        self.st_dir = (0.0, 0.0)

    EDGE_BLEND = 0.12   # s: crossfade from the held swipe output to the ring vector

    def _grazing(self, smooth, stable):
        """True while the current touch should give no signal: it landed in the outer dead
        zone and has not come inside yet, or (graze filter) it landed on the rim and has
        neither come inside graze_r nor travelled graze_move."""
        c = self.c
        if smooth is None:
            self.graze = None
            return False
        r = math.hypot(*smooth) / FULL
        if self.graze is None:
            self.graze_out = self.outside
            rim = c.graze_on and r >= c.graze_r
            self.graze = stable if (self.graze_out or rim) else False
        if self.graze is not False:
            if self.graze_out:
                if not self.outside:            # entered the working area
                    self.graze_out = False
                    self.graze = stable if c.graze_on and r >= c.graze_r else False
            else:
                moved = math.hypot(stable[0] - self.graze[0], stable[1] - self.graze[1]) / FULL
                if not c.graze_on or r < c.graze_r or moved > c.graze_move:
                    self.graze = False
        return self.graze is not False

    POS_STILL = 0.05    # finger "stays put" while within 5% of the radius of where it stopped

    def _soft_pos(self, pos, now):
        """Trackjoy soft start: the touch point starts as neutral (no jerk towards where the
        finger landed), and that offset is then eaten up - by pos_catch of every bit of finger
        travel (so the output always moves the way the finger moves) and, once the finger
        stays put, fully within pos_settle. After that it is the absolute pad position."""
        c = self.c
        if not c.pos_soft or pos is None:
            self.off = None
            return pos
        dt = max(0.0, min(0.1, now - self.off_t))
        self.off_t = now
        if self.off is None:
            self.off, self.off_prev = [pos[0], pos[1]], pos
            self.off_still = (pos[0], pos[1], now, math.hypot(*pos))
            return 0.0, 0.0
        m = math.hypot(*self.off)
        if m > 0:
            eat = c.pos_catch * math.hypot(pos[0] - self.off_prev[0], pos[1] - self.off_prev[1])
            sx, sy, st, sm = self.off_still
            if math.hypot(pos[0] - sx, pos[1] - sy) > self.POS_STILL * FULL:
                self.off_still = (pos[0], pos[1], now, m)
            elif c.pos_settle > 0:
                eat += sm * dt / c.pos_settle
            k = max(0.0, m - eat) / m
            self.off = [self.off[0] * k, self.off[1] * k]
        self.off_prev = pos
        return pos[0] - self.off[0], pos[1] - self.off[1]

    def _leave_ring(self):
        self.in_ring = self.in_edge = False
        self.ring_since = None

    def edge_vector(self, pos, now):
        c = self.c
        if pos is None or not c.edge_on or c.edge_zone <= 0:
            self._leave_ring()
            return None
        r = math.hypot(*pos) / FULL
        inner = 1.0 - c.edge_zone
        self.in_ring = r >= (inner - 0.03 if self.in_ring else inner)
        if not self.in_ring or r == 0:
            self._leave_ring()
            return None
        if self.ring_since is None:
            self.ring_since = now
        if not self.in_edge:
            if now - self.ring_since < c.edge_delay:
                return None
            self.in_edge = True
            self.edge_started = True
            self.edge_t0 = now
        k = c.edge_speed / r
        return pos[0] * k, pos[1] * k

    def _stay_reset(self):
        self.st_moved = self.st_active = self.st_fading = False
        self.st_since = None
        self.st_out = self.st_peak = (0.0, 0.0)

    def stay_vector(self, pos):
        c = self.c
        r = math.hypot(*pos) / FULL
        dz = min(0.9, c.stay_deadzone)
        if r <= dz:
            return 0.0, 0.0
        m = min(1.0, (r - dz) / (1.0 - dz)) * c.stay_speed * FULL
        if c.stay_dir == "swipe" and self.st_dir != (0.0, 0.0):
            ux, uy = self.st_dir
        else:
            ux, uy = pos[0] / (r * FULL), pos[1] / (r * FULL)
        return ux * m, uy * m

    def _stay(self, touching, pos, tx, ty, now):
        """Trackball while the finger moves; once it stops for stay_delay, a joystick whose
        strength grows with the distance from the centre. Both switches crossfade."""
        c = self.c
        if not c.stay_on or not touching or pos is None:
            self._stay_reset()
            return tx, ty

        def blend(target):
            f = min(1.0, (now - self.st_t0) / self.EDGE_BLEND)
            if f >= 1.0:
                self.st_fading = False
            return (self.st_from[0] + (target[0] - self.st_from[0]) * f,
                    self.st_from[1] + (target[1] - self.st_from[1]) * f)
        if tx or ty:                                   # finger moving: trackball
            self.st_moved, self.st_since = True, None
            vx, vy = self.trackball.v
            vm = math.hypot(vx, vy)
            if vm > 0:
                self.st_dir = (vx / vm, vy / vm)
            if self.st_active:                         # leaving stay: fade it out
                self.st_active, self.st_fading = False, True
                self.st_from, self.st_t0 = self.st_out, now
            out = blend((tx, ty)) if self.st_fading else (tx, ty)
            if math.hypot(*out) >= math.hypot(*self.st_peak) or now - self.st_peak_t > 0.15:
                self.st_peak, self.st_peak_t = out, now
            else:
                # the finger is slowing down (maybe about to stop): hold the recent peak so
                # the stick never dips towards centre before the joystick takes over
                out = self.st_peak
            self.st_out = out
            return out
        if not self.st_moved:
            return tx, ty
        if self.st_since is None:
            self.st_since = now
        if not self.st_active:
            if now - self.st_since < c.stay_delay:     # waiting: keep the swipe output
                self.st_out = self.st_peak
                return self.st_peak
            self.st_active, self.st_fading = True, True
            self.st_from, self.st_t0 = self.st_peak, now
            self.edge_started = True                   # same haptic tick as the edge ring
        out = blend(self.stay_vector(pos)) if self.st_fading else self.stay_vector(pos)
        self.st_out = out
        return out

    def update(self, touching, x, y, now):
        c = self.c
        mode = c.mode
        if mode == "none":
            touching = False
        filt = self.filter.update(touching, x, y, now, c)
        smooth, stable = filt if filt else (None, None)
        if mode not in ("none", "mouse") and self._grazing(smooth, stable):
            touching, smooth, stable = False, None, None
        if mode == "none":
            self._leave_ring()
            self.trackball.update(False, 0, 0, now, c)
            return 0.0, 0.0
        if mode == "mouse":
            self._leave_ring()
            if stable is not None and self.last_mouse is not None:
                fx = (stable[0] - self.last_mouse[0]) * c.mouse_sens + self.mouse_frac[0]
                fy = -(stable[1] - self.last_mouse[1]) * c.mouse_sens + self.mouse_frac[1]
                ix, iy = int(fx), int(fy)
                self.mouse_frac = [fx - ix, fy - iy]
                if ix or iy:
                    mouse_move(ix, iy)
            self.last_mouse = stable
            if stable is None:
                self.mouse_frac = [0.0, 0.0]
            return 0.0, 0.0
        self.last_mouse = None
        ax = ay = 0.0
        if mode in ("stick", "hybrid"):
            ppos = self._soft_pos(smooth, now) if mode == "hybrid" else smooth
            if ppos is not None:
                ax, ay = apply_deadzone(*ppos, c.deadzone, c.gain)
        tx = ty = 0.0
        if mode in ("trackball", "hybrid"):
            px, py = stable if stable is not None else (0, 0)
            tx, ty = self.trackball.update(touching, px, py, now, c)
            edge = self.edge_vector(smooth, now)
            if edge is not None:
                # crossfade from what the game saw last, so the stick never snaps to centre
                f = min(1.0, (now - self.edge_t0) / self.EDGE_BLEND)
                tx = self.hold[0] + (edge[0] - self.hold[0]) * f
                ty = self.hold[1] + (edge[1] - self.hold[1]) * f
                self.trackball.v = (0.0, 0.0)
                self.edge_lock = c.edge_block
                self._stay_reset()
            elif self.in_ring:
                # waiting out the ring delay: the finger has stopped, trackball speed is
                # falling to zero - keep the strongest recent output instead of dropping
                if math.hypot(tx, ty) >= math.hypot(*self.hold):
                    self.hold = (tx, ty)
                tx, ty = self.hold
            elif c.stay_on:
                self.edge_lock = False
                tx, ty = self._stay(touching, smooth, tx, ty, now)
            elif self.edge_lock:
                if c.edge_block:
                    tx, ty = self._after_edge(touching, smooth, tx, ty)
                else:
                    self.edge_lock = False
            if not self.in_ring:
                self.hold = (tx, ty) if touching else (0.0, 0.0)
        else:
            self._leave_ring()
        return ax + tx, ay + ty

    def _after_edge(self, touching, pos, tx, ty):
        if not touching or pos is None:
            self.edge_lock = False
            return tx, ty
        vx, vy = self.trackball.v
        vm, pm = math.hypot(vx, vy), math.hypot(*pos)
        if (tx == 0 and ty == 0) or vm == 0 or pm == 0:
            self.edge_lock = False
            return 0.0, 0.0
        if (vx * pos[0] + vy * pos[1]) / (vm * pm) < -0.5:
            self.trackball.v = (0.0, 0.0)
            return 0.0, 0.0
        self.edge_lock = False
        return tx, ty


class PadHaptics:
    MIN_GAP = 0.012

    def __init__(self, cfg):
        self.c = cfg
        self.filter = PadFilter()
        self.last = None
        self.travel = 0.0
        self.touching = False
        self.last_pulse = -1.0

    def update(self, touching, x, y, now, p, ticks=True, events=()):
        want = 0
        if touching and not self.touching:
            want = p.haptic_touch
        self.touching = touching
        filt = self.filter.update(touching, x, y, now, self.c)
        stable = filt[1] if filt else None
        if stable is None:
            self.last, self.travel = None, 0.0
        else:
            if self.last is not None and ticks:
                self.travel += math.hypot(stable[0] - self.last[0], stable[1] - self.last[1])
                step = max(1, p.haptic_step) / 100.0 * FULL
                if self.travel >= step:
                    self.travel %= step
                    want = max(want, p.haptic_move)
            self.last = stable
        for s in events:
            want = max(want, s)
        if want <= 0 or now - self.last_pulse < self.MIN_GAP:
            return 0
        self.last_pulse = now
        return want


class GyroProcessor:
    def __init__(self):
        self.v = (0.0, 0.0)
        self.frac = [0.0, 0.0]
        self.t = None
        self.rates = (0.0, 0.0)

    def update(self, raw, now, p, a, active):
        b = (a.gyro_bias_x, a.gyro_bias_y, a.gyro_bias_z)
        g = [(raw[k] - b[k]) * GYRO_DPS for k in range(3)]
        yaw = g[a.gyro_yaw_axis] * a.gyro_yaw_sign
        pitch = g[a.gyro_pitch_axis] * a.gyro_pitch_sign
        if p.gyro_invert_y:
            pitch = -pitch
        self.rates = (yaw, pitch)
        dt = 0.0 if self.t is None else min(0.05, now - self.t)
        self.t = now
        if not active:
            self.v = (0.0, 0.0)
            self.frac = [0.0, 0.0]
            return None
        tau = p.gyro_smooth_ms / 1000.0
        k = 1.0 - math.exp(-dt / tau) if tau > 0 and dt > 0 else 1.0
        self.v = (self.v[0] + (yaw - self.v[0]) * k, self.v[1] + (pitch - self.v[1]) * k)
        vx, vy = self.v
        mag = math.hypot(vx, vy)
        if mag <= p.gyro_deadzone:
            return None
        k = (mag - p.gyro_deadzone) / mag
        k *= 1.0 + p.gyro_accel / 100.0 * min(2.0, mag / 150.0)
        vx, vy = vx * k, vy * k * p.gyro_vratio / 100.0
        sens = max(1, p.gyro_sens)
        if p.gyro_out == "mouse":
            ppd = sens * 0.5
            fx = vx * dt * ppd + self.frac[0]
            fy = -vy * dt * ppd + self.frac[1]
            ix, iy = int(fx), int(fy)
            self.frac = [fx - ix, fy - iy]
            if ix or iy:
                mouse_move(ix, iy)
            return None
        full = 3000.0 / sens
        return vx / full * FULL, vy / full * FULL


# ------------------------------------------------------------------ context ---

class Ctx:
    """Shared, live-editable state: active profile, app config, runtime flags."""

    def __init__(self, profile, app):
        self.p = profile
        self.a = app
        self.gyro_on = True                 # toggled by the special action
        self.events = queue.Queue()         # ("profile", +1/-1) etc. for the GUI


# --------------------------------------------------------------- per slot ---

class Slot(threading.Thread):
    """One controller interface (the dongle has 4, one per paired controller)."""

    def __init__(self, info, ctx, stop, log=print):
        super().__init__(daemon=True)
        self.info, self.ctx, self.stop, self._log = info, ctx, stop, log
        self.label = f"{PIDS[info['product_id']]} #{info['interface_number']}"
        self.dev = None
        self.pad = None
        self.lizard_off_at = 0.0
        self.stick = (0, 0)
        self.lpad = (0, 0)
        self.lpad_touching = False
        self.lproc = PadProcessor(PadCfg(ctx, "l"))
        self.rproc = PadProcessor(PadCfg(ctx, "r"))
        self.lhap = PadHaptics(PadCfg(ctx, "l"))
        self.rhap = PadHaptics(PadCfg(ctx, "r"))
        self.gyro = GyroProcessor()
        self.engine = BindingEngine()
        self.keys_held = set()
        self.mouse_held = set()
        self.combo_state = {}
        self.last_dirs = {"LPAD": set(), "RPAD": set()}
        self.stick_mouse_frac = [0.0, 0.0]
        self.t_prev = None
        self.calib = None
        self.view = {}
        self.want_off = False
        self.want_test_pulse = False
        self.gyro_enabled = False
        self.last_active = time.time()
        self.act_prev = None
        # link diagnostics
        self.tx = collections.deque(maxlen=2000)    # (time, command byte) of feature reports
        self.slow_tx = 0
        self.rx_count = collections.Counter()
        self.battery = None                         # (mV, level) from status packets
        self.seen_types = set()
        self.last_state_at = 0.0
        self.health_at = time.time()
        # trackpad reach, learned per axis: without firmware "fast scan" the pads no longer
        # report up to +-32767 at the edge, so values are rescaled to the largest seen
        self.reach = {"l": [PAD_REACH0, PAD_REACH0], "r": [PAD_REACH0, PAD_REACH0]}
        self.tfilt = (TriggerFilter(), TriggerFilter())
        # pairing (driven by Mapper)
        self.mapper = None
        self.pair_cmd = None    # True/False: open/close the pairing window on the next loop
        self.pair_on = False

    @property
    def connected(self):
        return self.pad is not None

    def log(self, msg):
        self._log(f"[{self.label}] {msg}")

    # ---- device
    def send(self, payload):
        t = time.time()
        send_feature(self.dev, payload)
        took = time.time() - t
        self.tx.append((t, payload[0]))
        if took > 0.05:
            self.slow_tx += 1
            if self.slow_tx <= 20:
                self.log(f"slow feature report 0x{payload[0]:02x}: {took * 1000:.0f} ms")

    def tx_summary(self, window):
        now = time.time()
        c = collections.Counter(f"{cmd:02x}" for t, cmd in self.tx if now - t <= window)
        return f"{sum(c.values())} in {window} s " + (str(dict(c)) if c else "")

    def link_report(self, why, raw):
        now = time.time()
        bat = f"{self.battery[0]} mV / {self.battery[1]}%" if self.battery else "unknown"
        if self.tx and self.last_state_at:
            t, cmd = self.tx[-1]
            why += (f" (last command 0x{cmd:02x} sent {(self.last_state_at - t) * 1000:+.0f} ms "
                    f"relative to the last state packet)")
        self.log(f"{why}: raw={bytes(raw[:16]).hex(' ')}; last state packet "
                 f"{now - self.last_state_at:.2f} s ago; battery {bat}; feature reports "
                 f"{self.tx_summary(1)}, {self.tx_summary(10)}; slow sends {self.slow_tx}; "
                 f"packets since connect {dict(self.rx_count)}")

    def on_status(self, r):
        mv = r[12] | (r[13] << 8)
        level = r[14]
        if self.battery is None or abs(mv - self.battery[0]) >= 50 or level != self.battery[1]:
            self.log(f"status: battery {mv} mV / {level}%  raw={bytes(r[:16]).hex(' ')}")
        self.battery = (mv, level)

    def apply_pairing(self, on):
        """Open/close the dongle's pairing window (same bytes as SDL: flag + 60 s timeout)."""
        self.pair_cmd = None
        try:
            self.send([DONGLE_ENABLE_PAIRING, 0x02, 1 if on else 0, PAIR_SECONDS if on else 0])
            self.pair_on = on
            self.log("dongle: pairing " + ("enabled" if on else "disabled"))
        except OSError as e:
            self.log(f"dongle: pairing command failed: {e}")
            if on and self.mapper is not None:
                self.mapper.pair_finish("failed")

    def commit_device(self):
        """Tell the dongle to keep this controller, as SDL does on every wireless link."""
        try:
            self.send([DONGLE_COMMIT_DEVICE])
            self.log("dongle: commit device sent")
        except OSError as e:
            self.log(f"dongle: commit device failed: {e}")

    def disable_lizard(self):
        for p in LIZARD_OFF:
            self.send(p)
        self.lizard_off_at = time.time()
        self.gyro_enabled = False

    def restore_lizard(self):
        try:
            for p in LIZARD_ON:
                self.send(p)
        except Exception:
            pass

    def pulse(self, side, strength):
        if strength > 0:
            self.send([0x8F, 0x07, side] + haptic_pulse(strength))

    def on_connect(self):
        if self.pad is None:
            self.pad = vg.VX360Gamepad()
            self.log("connected")
        self.last_active = time.time()
        if time.time() - self.lizard_off_at > 2:   # the dongle reports each link twice
            self.disable_lizard()

    def release_all(self):
        for k in list(self.keys_held):
            try:
                key_event(k, False)
            except Exception:
                pass
        for m in list(self.mouse_held):
            try:
                mouse_button(m, False)
            except Exception:
                pass
        self.keys_held.clear()
        self.mouse_held.clear()
        self.engine.reset()

    def on_disconnect(self):
        self.release_all()
        if self.pad is not None:
            try:
                self.pad.reset()
                self.pad.update()
            except Exception:
                pass
            self.pad = None
            self.view = {}
            self.log("disconnected; pad reach " + " ".join(
                f"{k}={v[0]/FULL:.2f}x{v[1]/FULL:.2f}" for k, v in self.reach.items()))

    def run(self):
        try:
            self.dev = hid.device()
            self.dev.open_path(self.info["path"])
        except OSError as e:
            self.log(f"open failed: {e}")
            return
        self.log("opened")
        if self.info["product_id"] == 0x1102:
            self.on_connect()
        last_rx = time.time()
        silent_logged = False
        errors = 0
        try:
            while not self.stop.is_set():
                r = self.dev.read(64, 100)
                now = time.time()
                if self.pair_cmd is not None:
                    self.apply_pairing(self.pair_cmd)
                if self.pad is not None:
                    self.housekeeping()
                if not r or len(r) < 4:
                    # diagnostics: a connected controller that stops talking
                    if self.pad is not None and not silent_logged and now - last_rx > 10:
                        self.log("no packets for 10 s while connected")
                        silent_logged = True
                    continue
                if silent_logged:
                    self.log(f"packets resumed after {now - last_rx:.1f} s (type 0x{r[2]:02x})")
                    silent_logged = False
                last_rx = now
                kind = r[2]
                self.rx_count[f"{kind:02x}"] += 1
                if kind not in self.seen_types:
                    self.seen_types.add(kind)
                    self.log(f"first packet of type 0x{kind:02x}: {bytes(r[:20]).hex(' ')}")
                if kind == PKT_WIRELESS:
                    if r[4] in (WL_ESTABLISHED, WL_NEWLY_PAIRED):
                        self.log(f"wireless: controller linked raw={bytes(r[:8]).hex(' ')}")
                        self.rx_count.clear()
                        self.slow_tx = 0
                        if self.pad is None:
                            self.commit_device()
                            if self.mapper is not None:
                                self.mapper.on_link(self, r[4])
                        self.on_connect()
                    elif r[4] == 0x01:
                        self.link_report("wireless: controller unlinked", r)
                        self.on_disconnect()
                    else:
                        self.log(f"wireless event: {bytes(r[:16]).hex(' ')}")
                elif kind == PKT_STATUS and len(r) >= 15:
                    self.on_status(r)
                elif kind == PKT_STATE and len(r) >= 28:
                    self.last_state_at = now
                    if self.pad is None:
                        self.on_connect()
                    try:
                        self.handle_state(bytes(r))
                    except Exception:   # a mapping bug must not kill the device thread
                        errors += 1
                        if errors <= 5:
                            self.log("mapping error:\n" + traceback.format_exc())
        except OSError as e:
            self.log(f"device error: {e}")
        except Exception:
            self.log("thread crashed:\n" + traceback.format_exc())
        finally:
            if self.pair_on:
                try:
                    self.apply_pairing(False)
                except Exception:
                    pass
            self.restore_lizard()
            self.on_disconnect()
            self.dev.close()

    def note_activity(self, btn, lt, rt, lx, ly, rx, ry, graw):
        """Any real use keeps the controller awake: buttons, triggers, pads, stick, motion."""
        cur = (btn, lt, rt, lx, ly, rx, ry)
        prev = self.act_prev
        active = (prev is None or btn != prev[0]
                  or abs(lt - prev[1]) > 8 or abs(rt - prev[2]) > 8
                  or max(abs(cur[i] - prev[i]) for i in range(3, 7)) > 1500)
        if not active and self.gyro_enabled:
            a = self.ctx.a
            b = (a.gyro_bias_x, a.gyro_bias_y, a.gyro_bias_z)
            active = max(abs(graw[k] - b[k]) for k in range(3)) * GYRO_DPS > 8.0
        if active:
            self.act_prev = cur
            self.last_active = time.time()

    def housekeeping(self):
        if time.time() - self.health_at > 300:
            self.health_at = time.time()
            bat = f"{self.battery[0]} mV / {self.battery[1]}%" if self.battery else "unknown"
            self.log(f"health: battery {bat}; feature reports {self.tx_summary(60)}; "
                     f"packets since connect {dict(self.rx_count)}; pad reach "
                     + " ".join(f"{k}={v[0]/FULL:.2f}x{v[1]/FULL:.2f}" for k, v in self.reach.items()))
        idle_min = self.ctx.a.idle_off_min
        if idle_min > 0 and not self.want_off and time.time() - self.last_active > idle_min * 60:
            self.log(f"idle for {idle_min} min: powering off")
            self.last_active = time.time()
            self.want_off = True
        if self.want_off:
            self.want_off = False
            self.release_all()
            self.send(TURN_OFF)
            self.log("power off sent")
        want_gyro = self.ctx.p.gyro_out != "off" or self.calib is not None
        if want_gyro != self.gyro_enabled:
            self.send(GYRO_ON if want_gyro else GYRO_OFF)
            self.gyro_enabled = want_gyro
        if self.want_test_pulse:
            self.want_test_pulse = False
            s = max(self.ctx.p.haptic_touch, self.ctx.p.haptic_move, 30)
            self.pulse(HAPTIC_RIGHT, s)
            self.pulse(HAPTIC_LEFT, s)

    # ---- mapping
    def special(self, action):
        if action == "power_off":
            self.want_off = True
        elif action == "gyro_toggle":
            self.ctx.gyro_on = not self.ctx.gyro_on
        elif action in ("profile_next", "profile_prev"):
            self.ctx.events.put(("profile", 1 if action == "profile_next" else -1))

    def gyro_switch(self, p, btn, lt, rt, rtouch):
        """Gyro activation: any of the chosen schema tags held; none chosen = always."""
        if not p.gyro_act:
            return True
        st = {"A": B_A, "B": B_B, "X": B_X, "Y": B_Y, "LB": B_LB, "RB": B_RB, "BACK": B_BACK,
              "START": B_START, "STEAM": B_STEAM, "LGRIP": B_LGRIP, "RGRIP": B_RGRIP,
              "LT_CLICK": B_LT_FULL, "RT_CLICK": B_RT_FULL, "STICK:click": B_STICK_CLICK}
        sdz = max(p.stick_deadzone / 100.0, 0.15) * FULL
        for t in p.gyro_act:
            if t in st:
                on = btn & st[t]
            elif t in ("LT", "RT"):     # trigger travel, without needing the click
                raw, dz = (lt, p.lt_deadzone) if t == "LT" else (rt, p.rt_deadzone)
                on = raw > max(26, dz * 2.55)
            elif t == "RPAD:ring":
                on = rtouch
            elif t == "LPAD:ring":
                on = self.lpad_touching
            elif t == "RPAD:click":
                on = btn & B_RPAD_CLICK
            elif t == "LPAD:click":
                on = self.lpad_touching and btn & B_LPAD_CLICK   # stick click sets it too
            elif t == "STICK:ring":
                on = not self.lpad_touching and math.hypot(*self.stick) > sdz
            else:
                on = False
            if on:
                return True
        return False

    @staticmethod
    def outer_scale(x, y, dz_pct):
        """Outer dead zone: the inner edge of the zone becomes 100%, the zone itself adds
        nothing. Returns (x, y, in_dead_zone)."""
        dz = max(0.0, min(0.5, dz_pct / 100.0))
        if dz <= 0:
            return x, y, False
        x, y = x / (1.0 - dz), y / (1.0 - dz)
        m = math.hypot(x, y)
        if m > FULL:
            return x * FULL / m, y * FULL / m, True
        return x, y, False

    def stretch(self, side, x, y):
        """Scale a trackpad point so the learned edge maps to full range."""
        m = self.reach[side]
        ax, ay = abs(x), abs(y)
        if ax > m[0]:
            m[0] = min(FULL, ax)
        if ay > m[1]:
            m[1] = min(FULL, ay)
        return x * FULL / m[0], y * FULL / m[1]

    def handle_state(self, r):
        ctx = self.ctx
        p, a = ctx.p, ctx.a
        now = time.perf_counter()
        dt = 0.0 if self.t_prev is None else min(0.05, now - self.t_prev)
        self.t_prev = now
        btn = r[8] | (r[9] << 8) | (r[10] << 16)
        lt, rt = r[11], r[12]
        lx, ly, rx, ry = struct.unpack_from("<hhhh", r, 16)
        graw = struct.unpack_from("<hhh", r, 34) if len(r) >= 40 else (0, 0, 0)
        self.note_activity(btn, lt, rt, lx, ly, rx, ry, graw)

        if self.calib is not None:  # raw values
            if btn & B_RPAD_TOUCH:
                self.calib["r"].append((now, rx, ry))
            if btn & B_LPAD_TOUCH:
                self.calib["l"].append((now, lx, ly))
            else:
                self.calib["stick"].append((now, lx, ly))
            if self.gyro_enabled:
                self.calib["gyro"].append((now, *graw))

        # device calibration
        if btn & B_RPAD_TOUCH:
            rx, ry = self.stretch("r", rx, ry)
            rx, ry, self.rproc.outside = self.outer_scale(rx, ry, p.r_outer_dz)
        if btn & B_LPAD_TOUCH:
            lx, ly = self.stretch("l", lx, ly)
            lx, ly, self.lproc.outside = self.outer_scale(lx, ly, p.l_outer_dz)
            lx, ly = rotate(lx, ly, a.lpad_rot)
        else:
            k = a.stick_range / 100.0
            lx, ly = rotate(lx - a.stick_cx, ly - a.stick_cy, a.stick_rot)
            lx, ly = lx * k, ly * k
        rx, ry = rotate(rx, ry, a.rpad_rot)
        lx, ly, rx, ry = clamp16(lx), clamp16(ly), clamp16(rx), clamp16(ry)

        # left pad and stick share fields; alternate packets when both are used
        both = btn & B_LPAD_AND_STICK
        if btn & B_LPAD_TOUCH:
            self.lpad, self.lpad_touching = (lx, ly), True
            if not both:
                self.stick = (0, 0)
        else:
            self.stick = (lx, ly)
            if not both:
                self.lpad, self.lpad_touching = (0, 0), False
        rtouch = bool(btn & B_RPAD_TOUCH)
        lclick = self.lpad_touching and bool(btn & B_LPAD_CLICK)
        rclick = bool(btn & B_RPAD_CLICK)

        # ---- analog outputs
        sticks = {"lstick": [0.0, 0.0], "rstick": [0.0, 0.0]}

        def add(target, vec):
            if target in sticks and vec:
                sticks[target][0] += vec[0]
                sticks[target][1] += vec[1]

        if p.stick_mode in sticks:
            add(p.stick_mode, apply_deadzone(*self.stick, p.stick_deadzone / 100.0))
        elif p.stick_mode == "mouse":
            vx, vy = apply_deadzone(*self.stick, p.stick_deadzone / 100.0)
            speed = p.stick_mouse_sens * 20.0  # px/s at full tilt
            fx = vx / FULL * speed * dt + self.stick_mouse_frac[0]
            fy = -vy / FULL * speed * dt + self.stick_mouse_frac[1]
            ix, iy = int(fx), int(fy)
            self.stick_mouse_frac = [fx - ix, fy - iy]
            if ix or iy:
                mouse_move(ix, iy)
        add(p.l_target, self.lproc.update(self.lpad_touching, *self.lpad, now))
        add(p.r_target, self.rproc.update(rtouch, rx, ry, now))

        gyro_active = (p.gyro_out != "off" and self.gyro_enabled and ctx.gyro_on
                       and self.gyro_switch(p, btn, lt, rt, rtouch))
        gvec = self.gyro.update(graw, now, p, a, gyro_active)
        if gvec is not None:
            add(p.gyro_out, gvec)

        # ---- directions (virtual buttons)
        sdirs = directions(*self.stick, p.stick_arrows_threshold / 100.0, p.stick_diagonals)

        def pad_dirs(pre, touching, click, pos):
            if not getattr(p, f"{pre}_arrows_on"):
                return set()
            act = touching if getattr(p, f"{pre}_arrows_act") == "touch" else click
            if not act:
                return set()
            return directions(*pos, getattr(p, f"{pre}_arrows_threshold") / 100.0,
                              getattr(p, f"{pre}_diagonals"))
        ldirs = pad_dirs("l", self.lpad_touching, lclick, self.lpad)
        rdirs = pad_dirs("r", rtouch, rclick, (rx, ry))

        pressed = {
            "A": btn & B_A, "B": btn & B_B, "X": btn & B_X, "Y": btn & B_Y,
            "LB": btn & B_LB, "RB": btn & B_RB, "BACK": btn & B_BACK,
            "START": btn & B_START, "STEAM": btn & B_STEAM,
            "LGRIP": btn & B_LGRIP, "RGRIP": btn & B_RGRIP,
            "LT_CLICK": btn & B_LT_FULL, "RT_CLICK": btn & B_RT_FULL,
            "STICK_CLICK": btn & B_STICK_CLICK, "LPAD_CLICK": lclick, "RPAD_CLICK": rclick,
        }
        for src, ds in (("STICK", sdirs), ("LPAD", ldirs), ("RPAD", rdirs)):
            for d in ("UP", "DOWN", "LEFT", "RIGHT"):
                pressed[f"{src}_{d}"] = d in ds
        raw_pressed = {k: bool(v) for k, v in pressed.items()}

        # ---- combos: modifier held + button pressed -> special action
        for i, c in enumerate(p.combos):
            mod, b2, act = c.get("mod"), c.get("btn"), c.get("action")
            if not mod or not b2 or mod == b2:
                continue
            if raw_pressed.get(mod):
                if raw_pressed.get(b2) and not self.combo_state.get(i):
                    self.special(act)
                self.combo_state[i] = raw_pressed.get(b2, False)
                pressed[b2] = False  # don't pass the combo button to the game
            else:
                self.combo_state[i] = False

        active, edges = self.engine.update(pressed, now, p.bindings)

        # ---- apply targets
        mask = 0
        flt = self.tfilt[0].update(lt, now, p.lt_smooth_on, p.lt_smooth_ms, p.lt_jitter)
        frt = self.tfilt[1].update(rt, now, p.rt_smooth_on, p.rt_smooth_ms, p.rt_jitter)
        trig = [trigger_curve(flt, p.lt_deadzone, p.lt_full),
                trigger_curve(frt, p.rt_deadzone, p.rt_full)]
        keys, mbtn = set(), set()
        for t in active:
            kind, _, tid = t.partition(":")
            if kind == "x":
                if tid in XBOX_BITS:
                    mask |= XBOX_BITS[tid]
                elif tid == "LT":
                    trig[0] = 255
                elif tid == "RT":
                    trig[1] = 255
                elif tid[:3] in ("LS_", "RS_"):
                    st = sticks["lstick" if tid[0] == "L" else "rstick"]
                    d = tid[3:]
                    if d == "UP": st[1] = FULL
                    elif d == "DOWN": st[1] = -FULL
                    elif d == "LEFT": st[0] = -FULL
                    elif d == "RIGHT": st[0] = FULL
            elif kind == "k" and tid in KEYS:
                keys.add(tid)
            elif kind == "m" and tid in MOUSE_BTN:
                mbtn.add(tid)
        for t in edges:
            kind, _, tid = t.partition(":")
            if kind == "s":
                self.special(tid)
            elif t == "m:WHEEL_UP":
                mouse_wheel(True)
            elif t == "m:WHEEL_DOWN":
                mouse_wheel(False)
        for k in keys - self.keys_held:
            key_event(k, True)
        for k in self.keys_held - keys:
            key_event(k, False)
        self.keys_held = keys
        for b in mbtn - self.mouse_held:
            mouse_button(b, True)
        for b in self.mouse_held - mbtn:
            mouse_button(b, False)
        self.mouse_held = mbtn

        lout = clamp_radial(*sticks["lstick"])
        rout = clamp_radial(*sticks["rstick"])
        pad = self.pad
        pad.report.wButtons = int(mask)
        pad.left_trigger(value=trig[0])
        pad.right_trigger(value=trig[1])
        pad.left_joystick(x_value=lout[0], y_value=lout[1])
        pad.right_joystick(x_value=rout[0], y_value=rout[1])
        pad.update()

        # ---- haptics
        l_evt, r_evt = self.lproc.edge_started, self.rproc.edge_started
        self.lproc.edge_started = self.rproc.edge_started = False
        if p.haptic_on:
            ev_r = [p.haptic_edge] if r_evt else []
            if p.r_arrows_on and p.r_arrows_act == "touch" and rdirs - self.last_dirs["RPAD"]:
                ev_r.append(p.haptic_move)
            ev_l = [p.haptic_edge] if l_evt else []
            if p.l_arrows_on and p.l_arrows_act == "touch" and ldirs - self.last_dirs["LPAD"]:
                ev_l.append(p.haptic_move)
            self.pulse(HAPTIC_RIGHT, self.rhap.update(rtouch, rx, ry, now, p,
                                                      ticks=p.r_mode != "none", events=ev_r))
            self.pulse(HAPTIC_LEFT, self.lhap.update(self.lpad_touching, *self.lpad, now, p,
                                                     ticks=p.l_mode != "none", events=ev_l))
        self.last_dirs = {"LPAD": ldirs, "RPAD": rdirs}

        self.view = {
            "lpad": self.lpad if self.lpad_touching else None,
            "rpad": (rx, ry) if rtouch else None,
            "stick": self.stick,
            "l_edge": self.lproc.in_edge, "r_edge": self.rproc.in_edge,
            "lout": lout, "rout": rout,
            "dirs": {"STICK": sdirs, "LPAD": ldirs, "RPAD": rdirs},
            "pressed": {k for k, v in raw_pressed.items() if v},
            "lt": lt, "rt": rt,
            "gyro": self.gyro.rates, "gyro_active": gyro_active,
            "xmask": int(mask), "trig": tuple(trig),
        }


# ----------------------------------------------------------------- mapper ---

def find_interfaces():
    out = [d for d in hid.enumerate(VALVE_VID)
           if d["product_id"] in PIDS and d["usage_page"] >= 0xFF00]
    return sorted(out, key=lambda d: (d["product_id"], d["interface_number"]))


class Mapper:
    """One Slot per controller interface; rescans so the dongle can be replugged."""

    def __init__(self, ctx, log=print):
        self.ctx, self._log = ctx, log
        self.stop_evt = threading.Event()
        self.slots = {}
        self.thread = None
        self.no_device = False
        # pairing: idle | waiting | paired | timeout | failed | no_dongle
        self.pair_state = "idle"
        self.pair_normal = False     # a controller linked the usual way while we waited
        self.pair_until = 0.0
        self.pair_slot = None

    @property
    def running(self):
        return self.thread is not None and self.thread.is_alive()

    def start(self):
        if self.running:
            return
        self.stop_evt = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        if not self.running:
            return
        self.stop_evt.set()
        self.thread.join(timeout=3)

    def _run(self):
        while not self.stop_evt.is_set():
            for path in [k for k, sl in self.slots.items() if not sl.is_alive()]:
                del self.slots[path]
            try:
                ifaces = find_interfaces()
            except Exception as e:
                self._log(f"enumerate failed: {e}")
                ifaces = []
            if bool(ifaces) == self.no_device:
                self._log("dongle found" if ifaces else "no Valve HID interfaces")
            self.no_device = not ifaces
            for d in ifaces:
                if d["path"] not in self.slots:
                    sl = Slot(d, self.ctx, self.stop_evt, self._log)
                    sl.mapper = self
                    self.slots[d["path"]] = sl
                    sl.start()
            self.stop_evt.wait(2.0)
        for sl in self.slots.values():
            sl.join(timeout=2)
        self.slots.clear()

    # ---- pairing a controller to the wireless dongle
    def start_pairing(self):
        """Open the dongle's pairing window on a free receiver slot."""
        free = [sl for sl in list(self.slots.values())
                if sl.is_alive() and sl.info["product_id"] == 0x1142 and sl.pad is None]
        if not free:
            self.pair_state = "no_dongle"
            return False
        self.pair_slot = free[0]
        self.pair_normal = False
        self.pair_until = time.time() + PAIR_SECONDS
        self.pair_state = "waiting"
        self._log(f"pairing started on {self.pair_slot.label}")
        self.pair_slot.pair_cmd = True
        return True

    def pair_finish(self, state):
        if self.pair_state != "waiting":
            return
        self.pair_state = state
        self._log(f"pairing finished: {state}")
        if self.pair_slot is not None and self.pair_slot.is_alive():
            self.pair_slot.pair_cmd = False
        self.pair_slot = None

    def pair_tick(self):
        if self.pair_state == "waiting":
            if not self.running:
                self.pair_finish("failed")
            elif time.time() > self.pair_until:
                self.pair_finish("timeout")

    def pair_left(self):
        return max(0, int(self.pair_until - time.time() + 0.99)) if self.pair_state == "waiting" else 0

    def on_link(self, slot, event):
        """Called from slot threads when a controller links."""
        if self.pair_state != "waiting":
            return
        if event == WL_NEWLY_PAIRED:
            self.pair_finish("paired")
        else:
            self.pair_normal = True
            self._log("pairing: a controller linked normally (not in pairing mode)")

    def connected_slots(self):
        return [sl for sl in list(self.slots.values()) if sl.connected]

    def power_off(self):
        slots = self.connected_slots()
        for sl in slots:
            sl.want_off = True
        return len(slots)

    def test_haptics(self):
        slots = self.connected_slots()
        for sl in slots:
            sl.want_test_pulse = True
        return len(slots)
