"""SC Mapper entry point (tray app)."""

import ctypes
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

MUTEX = "SCMapper.App.Instance"
SHOW_EVENT = "SCMapper.App.Show"


def main():
    k32 = ctypes.windll.kernel32
    k32.CreateMutexW(None, False, MUTEX)
    if k32.GetLastError() == 183:  # already running: ask it to show its window
        evt = k32.OpenEventW(0x0002, False, SHOW_EVENT)  # EVENT_MODIFY_STATE
        if evt:
            k32.SetEvent(evt)
        return
    show_evt = k32.CreateEventW(None, False, False, SHOW_EVENT)  # auto-reset

    from scmapper.config import Store
    store = Store()
    try:
        import vgamepad  # noqa: F401  (fails when the ViGEmBus driver is missing)
    except Exception:
        from scmapper import updater
        from scmapper.i18n import set_language, tr
        set_language(store.app.language)
        if ctypes.windll.user32.MessageBoxW(None, tr("vigem_required"), "SC Mapper",
                                            0x04 | 0x30) == 6:     # MB_YESNO | warning -> IDYES
            os.startfile(updater.VIGEM_URL + "/releases/latest")
        return

    from scmapper.qt_app import run
    hidden = "--minimized" in sys.argv or store.app.start_minimized
    sys.exit(run(store, start_hidden=hidden, show_event=show_evt))


if __name__ == "__main__":
    main()
