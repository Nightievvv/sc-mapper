"""Updates from GitHub releases: check the latest release, download its zip and swap the
installed files in place (only for the built exe; from source it just opens the release page)."""

import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import urllib.request
import zipfile

from . import VERSION

REPO = "Nightievvv/sc-mapper"
API_LATEST = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_URL = f"https://github.com/{REPO}/releases"
REPO_URL = f"https://github.com/{REPO}"
ASSET_RE = re.compile(r"^SCMapper-.*win64\.zip$", re.I)

VIGEM_URL = "https://github.com/nefarius/ViGEmBus"
VIGEM_DOWNLOAD = ("https://github.com/nefarius/ViGEmBus/releases/download/v1.22.0/"
                  "ViGEmBus_1.22.0_x64_x86_arm64.exe")

UA = {"User-Agent": "SC-Mapper-Updater", "Accept": "application/vnd.github+json"}


def parse_version(s):
    return tuple(int(n) for n in re.findall(r"\d+", s or "")[:3]) or (0,)


def frozen():
    return bool(getattr(sys, "frozen", False))


def vigem_installed():
    import winreg
    try:
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                       r"SYSTEM\CurrentControlSet\Services\ViGEmBus"))
        return True
    except OSError:
        return False


class Updater:
    """State machine run from worker threads; the UI polls `snapshot()`.
    state: idle / checking / latest / available / downloading / ready / error"""

    def __init__(self, log=print):
        self.log = log
        self.state = "idle"
        self.latest = ""
        self.notes = ""
        self.page = RELEASES_URL
        self.asset = None
        self.progress = 0.0
        self.error = ""
        self.lock = threading.Lock()

    def snapshot(self):
        with self.lock:
            return (self.state, self.latest, self.notes, round(self.progress, 2), self.error)

    def _set(self, **kw):
        with self.lock:
            for k, v in kw.items():
                setattr(self, k, v)

    # --- check -------------------------------------------------------------------------
    def check(self):
        if self.state in ("checking", "downloading"):
            return
        self._set(state="checking", error="")
        threading.Thread(target=self._check, daemon=True).start()

    def _check(self):
        try:
            req = urllib.request.Request(API_LATEST, headers=UA)
            with urllib.request.urlopen(req, timeout=15) as r:
                rel = json.load(r)
            tag = rel.get("tag_name", "")
            asset = next((a for a in rel.get("assets", []) if ASSET_RE.match(a.get("name", ""))), None)
            newer = parse_version(tag) > parse_version(VERSION)
            self._set(latest=tag.lstrip("v"), notes=rel.get("body") or "",
                      page=rel.get("html_url") or RELEASES_URL,
                      asset=asset and asset["browser_download_url"],
                      state="available" if newer else "latest")
            self.log(f"update check: latest {tag}, running {VERSION}")
        except Exception as e:
            self._set(state="error", error=str(e))
            self.log(f"update check failed: {e}")

    # --- install -----------------------------------------------------------------------
    def install(self, on_ready):
        """Download and unpack the release, then call on_ready(script) from the worker;
        the caller quits the app and the script swaps the files and restarts it."""
        if self.state != "available" or not self.asset or not frozen():
            return False
        self._set(state="downloading", progress=0.0, error="")
        threading.Thread(target=self._install, args=(on_ready,), daemon=True).start()
        return True

    def _install(self, on_ready):
        try:
            work = tempfile.mkdtemp(prefix="scmapper-update-")
            zpath = os.path.join(work, "update.zip")
            req = urllib.request.Request(self.asset, headers={"User-Agent": UA["User-Agent"]})
            with urllib.request.urlopen(req, timeout=30) as r, open(zpath, "wb") as f:
                total = int(r.headers.get("Content-Length") or 0)
                done = 0
                while True:
                    chunk = r.read(1 << 16)
                    if not chunk:
                        break
                    f.write(chunk)
                    done += len(chunk)
                    if total:
                        self._set(progress=done / total)
            out = os.path.join(work, "files")
            with zipfile.ZipFile(zpath) as z:
                z.extractall(out)
            # the zip holds an SCMapper folder (or the files directly)
            src = out
            if not os.path.exists(os.path.join(src, "SCMapper.exe")):
                subs = [os.path.join(out, d) for d in os.listdir(out)]
                src = next((d for d in subs if os.path.exists(os.path.join(d, "SCMapper.exe"))), None)
                if not src:
                    raise RuntimeError("SCMapper.exe not found in the release archive")
            script = self._write_script(work, src)
            self._set(state="ready", progress=1.0)
            self.log(f"update {self.latest} unpacked to {src}")
            on_ready(script)
        except Exception as e:
            self._set(state="error", error=str(e))
            self.log(f"update failed: {e}")

    @staticmethod
    def _write_script(work, src):
        dest = os.path.dirname(sys.executable)
        exe = os.path.join(dest, "SCMapper.exe")
        bat = os.path.join(work, "apply-update.cmd")
        with open(bat, "w", encoding="utf-8") as f:
            f.write(f"""@echo off
chcp 65001 >nul
rem waits for SC Mapper to exit, replaces its files, starts it again
:wait
tasklist /fi "PID eq {os.getpid()}" | find "{os.getpid()}" >nul && (ping -n 2 127.0.0.1 >nul & goto wait)
if exist "{dest}\\_internal" rmdir /s /q "{dest}\\_internal"
robocopy "{src}" "{dest}" /e /r:5 /w:1 /njh /njs /nfl /ndl >nul
start "" "{exe}"
rmdir /s /q "{work}" 2>nul
""")
        return bat

    @staticmethod
    def run_script(script):
        subprocess.Popen(["cmd.exe", "/c", script], stdin=subprocess.DEVNULL, creationflags=0x08000000 | 0x00000200,
                         close_fds=True)   # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
