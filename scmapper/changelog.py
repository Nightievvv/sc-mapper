"""Release history for Settings > About, read from the CHANGELOG files that ship with the
app (so an update brings its own changelog). CHANGELOG.md is English; translations live in
changelog/CHANGELOG.<code>.md and fall back to English.

Format:   ## [2.1.0] - 2026-12-07
          - entry
"""

import os
import re
import sys

HEAD = re.compile(r"^##\s*\[?v?([0-9][^\]\s]*)\]?\s*(?:[-\u2013\u2014]\s*(.+))?$")


def base_dir():
    if getattr(sys, "frozen", False):
        return getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def parse(text):
    out = []
    for line in text.splitlines():
        line = line.rstrip()
        m = HEAD.match(line)
        if m:
            out.append({"version": m.group(1), "date": (m.group(2) or "").strip(), "items": []})
        elif out and re.match(r"^\s*[-*]\s+", line):
            out[-1]["items"].append(re.sub(r"^\s*[-*]\s+", "", line))
        elif out and out[-1]["items"] and line.startswith("  ") and line.strip():
            out[-1]["items"][-1] += " " + line.strip()      # wrapped entry
    return out


def load(lang="en"):
    root = base_dir()
    paths = [os.path.join(root, "changelog", f"CHANGELOG.{lang}.md")] if lang != "en" else []
    paths.append(os.path.join(root, "CHANGELOG.md"))
    for p in paths:
        try:
            with open(p, encoding="utf-8") as f:
                entries = parse(f.read())
            if entries:
                return entries
        except OSError:
            pass
    return []


def section(version, lang="en"):
    """Plain-text entries of one version (for release notes)."""
    for e in load(lang):
        if e["version"] == version:
            return "\n".join("- " + i for i in e["items"])
    return ""
