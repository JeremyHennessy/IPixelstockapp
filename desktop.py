"""Installed Windows entry point. The tray and Bluetooth event loops run on separate threads."""
import asyncio
import ctypes
import os
import sys
import threading
import time
import traceback
from pathlib import Path

HOME = Path(os.environ["LOCALAPPDATA"]) / "MarketTape"
HOME.mkdir(parents=True, exist_ok=True)
PORT = HOME / "control.port"
BACKGROUND = "--background" in sys.argv
SMOKE = "--smoke" in sys.argv
kernel = ctypes.WinDLL("kernel32", use_last_error=True)
kernel.CreateMutexW.restype = ctypes.c_void_p
kernel.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]


def show_error(message):
    if not SMOKE:
        ctypes.windll.user32.MessageBoxW(None, message, "Market Tape", 16)


def open_controls():
    for _ in range(40):
        try:
            port = int(PORT.read_text())
            if 1024 < port < 65536:
                os.startfile(f"http://127.0.0.1:{port}/")
                return
        except (ValueError, OSError):
            pass
        time.sleep(.1)
    show_error("Unable to open the controls. Quit Market Tape by the clock and reopen it.")


def main():
    mutex = kernel.CreateMutexW(None, False, "Local\\MarketTapeIPixel")
    if not mutex:
        raise ctypes.WinError(ctypes.get_last_error())
    if ctypes.get_last_error() == 183:
        if not BACKGROUND:
            open_controls()
        return
    PORT.unlink(missing_ok=True)
    import pystray
    from PIL import Image
    import ticker
    from bleak.backends.winrt.client import BleakClientWinRT

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    ticker.installed = True
    ticker.autorun = ticker.start_at_login()
    server = ticker.start(loop)
    PORT.write_text(str(server.server_port))
    if SMOKE:
        import urllib.request
        assert b"Market Tape" in urllib.request.urlopen("http://"+ticker.host+"/", timeout=5).read()
        assert BleakClientWinRT
        server.shutdown()
        PORT.unlink(missing_ok=True)
        print("Windows local dashboard and Bluetooth runtime loaded")
        return

    def quit_app(icon, item):
        loop.call_soon_threadsafe(loop.stop)
        icon.stop()

    tray = pystray.Icon("MarketTape", Image.open(ticker.ROOT/"MarketTape.ico"),
                        "Market Tape • Double-click to open",
                        menu=pystray.Menu(
                            pystray.MenuItem("Open Market Tape", open_controls, default=True),
                            pystray.MenuItem("Quit Market Tape", quit_app)))
    tray.run_detached()
    if not BACKGROUND:
        threading.Thread(target=open_controls, daemon=True).start()
    tasks = [loop.create_task(ticker.feed()), loop.create_task(ticker.display())]
    try:
        loop.run_forever()
    finally:
        PORT.unlink(missing_ok=True)
        server.shutdown()
        for task in tasks:
            task.cancel()
        loop.run_until_complete(asyncio.gather(*tasks, return_exceptions=True))
        loop.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        (HOME/"startup-error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        show_error(f"Market Tape could not start. {e}\n\nDetails are in {HOME}\\startup-error.txt")
        raise
