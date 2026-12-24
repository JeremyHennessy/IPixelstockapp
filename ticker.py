"""Market Tape • loopback control panel and iPixel display worker."""
import asyncio
import base64
import io
import json
import math
import re
import threading
import time
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pypixelcolor import AsyncClient
from bleak import BleakScanner

ROOT = Path(__file__).resolve().parent
CONFIG = Path.home() / ".ipixel-stock.json"
DEFAULT = dict(symbols=["AAPL", "RY.TO", "NVDA"], seconds=10, scroll=True)
SYMBOL = re.compile(r"[A-Z0-9][A-Z0-9.-]{0,9}")
settings = DEFAULT.copy()
quotes = {}
devices = {}
target = ""
status = "Preview only"
busy = False
test_until = 0
refresh = 0
frame = {}
current = ""
switch = 0
paused = False


VERSION = "1.0.0"
installed = autorun = False
saved_panel = ""
last_check = 0
update_note = ""
update_ready = False
brightness = None


def persist():
    tmp = CONFIG.with_suffix(".tmp")
    tmp.write_text(json.dumps(dict(settings, panel=saved_panel, brightness=brightness)))
    tmp.replace(CONFIG)


def start_at_login(enable=None):
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_READ | winreg.KEY_WRITE) as key:
        if enable is True:
            command = f'"{ROOT / "runtime" / "pythonw.exe"}" "{ROOT / "desktop.py"}" --background'
            winreg.SetValueEx(key, "MarketTape", 0, winreg.REG_SZ, command)
        elif enable is False:
            try:
                winreg.DeleteValue(key, "MarketTape")
            except FileNotFoundError:
                pass
        try:
            return bool(winreg.QueryValueEx(key, "MarketTape")[0])
        except FileNotFoundError:
            return False


def latest_version():
    req = urllib.request.Request("https://api.github.com/repos/JeremyHennessy/IPixelstockapp/releases/latest",
                                 headers={"User-Agent": "MarketTape/"+VERSION})
    with urllib.request.urlopen(req, timeout=8) as response:
        info = json.load(response)
    version = info["tag_name"].removeprefix("v")
    if not re.fullmatch(r"\d+\.\d+\.\d+", version) or not any(
            a["name"] == "MarketTape-Setup.exe" for a in info["assets"]):
        raise ValueError()
    return version


def validate(data):
    names = data["symbols"]
    if not isinstance(names, list) or not 1 <= len(names) <= 16 or not all(
        isinstance(s, str) and SYMBOL.fullmatch(s) for s in names
    ):
        raise ValueError("Choose 1 to 16 valid ticker symbols.")
    if data["seconds"] not in (6, 10, 15, 25, 40) or type(data["scroll"]) is not bool:
        raise ValueError("Invalid display settings")
    return dict(symbols=list(dict.fromkeys(names)), seconds=int(data["seconds"]), scroll=data["scroll"])


def fetch(symbol):
    for host in ("query1", "query2"):
        try:
            url = f"https://{host}.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range=5d"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as response:
                result = json.load(response)["chart"]["result"][0]
            m = result["meta"]
            price, stamp = float(m["regularMarketPrice"]), int(m["regularMarketTime"])
            if m["symbol"].upper() != symbol or not math.isfinite(price) or price <= 0:
                raise ValueError()
            pct = m.get("regularMarketChangePercent")
            if pct is None:
                # 5-day chartPreviousClose may predate the previous trading session.
                offset = int(m["gmtoffset"])
                day = (stamp + offset) // 86400
                closes = result["indicators"]["quote"][0]["close"]
                prior = [c for t, c in zip(result["timestamp"], closes)
                         if c and (t + offset) // 86400 < day]
                if prior:
                    pct = 100 * (price / prior[-1] - 1)
            pct = (round(float(pct), 2) or 0.0) if pct is not None and math.isfinite(float(pct)) and abs(float(pct)) < 1e8 else None
            if price > 1e12:
                raise ValueError()
            return dict(price=f"{price:.2f}" if price >= 1 else f"{price:.4f}",
                        pct=pct, stamp=stamp, currency=m["currency"],
                        name=m.get("shortName") or m.get("longName") or symbol)
        except Exception:
            continue
    return {"error": "Quote unavailable"}


async def feed():
    global busy, refresh, last_check
    while True:
        due = [s for s in settings["symbols"] if s not in quotes]
        if time.monotonic() >= refresh:
            due = settings["symbols"][:]
            refresh = time.monotonic() + 120
        if due:
            busy = True
            async def update(s):
                result = await asyncio.to_thread(fetch, s)
                if s in settings["symbols"]:
                    quotes[s] = result
            await asyncio.gather(*(update(s) for s in due))
            last_check = int(time.time())
            busy = False
        await asyncio.sleep(.4)


# Each hex byte is one LED column, top bit at position zero.
GLYPHS = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.+-% ",
    ("7e0909097e 7f49494936 3e41414122 7f4141221c 7f494941 7f090901 "
     "3e41415172 7f0808087f 417f41 2040413f 7f08142241 7f404040 "
     "7f020c027f 7f0408107f 3e4141413e 7f09090906 3e4151215e 7f09192946 "
     "2649494932 01017f0101 3f4040403f 1f2040201f 7f2018207f 6314081463 "
     "0304780403 6151494543 3e41413e 427f40 62514946 22494936 1814127f "
     "27454539 3e494932 01710907 36494936 2649493e 60 08083e0808 08080808 "
     "6313086463 0000").split()))


def lettering(image, parts):
    runs = []
    for string, colour in parts:
        if not string:
            continue
        columns = []
        for char in string.upper():
            columns.extend(bytes.fromhex(GLYPHS[char]))
            columns.append(0)
        runs.append((columns[:-1], bytes.fromhex(colour)))
    width = sum(len(cols) for cols, _ in runs) + 3*(len(runs)-1)
    if width > 96:
        return False
    x = (96-width)//2
    for cols, rgb in runs:
        for col in cols:
            for y in range(7):
                if col & (1 << y):
                    image.putpixel((x, y+4), tuple(rgb))
            x += 1
        x += 3
    return True


def render(symbol, q, testing=False):
    image = Image.new("RGB", (96, 16))
    draw = ImageDraw.Draw(image)
    pct = q.get("pct")
    change = "" if pct is None else f"{pct:+.2f}%"
    color = "ff4059" if pct and pct < 0 else "26ff91" if pct else "ffd05c"
    if testing:
        parts = [("PIXEL", "51dfff"), ("96x16", "ffffff"), ("OK", "26ff91")]
    elif not q:
        parts = [("MARKET TAPE", "51dfff")]
    elif q.get("error"):
        parts = [("NO DATA", "ffba42")]
    else:
        parts = [(symbol, "53caff"), (q["price"], "ffffff"), (change, color)]
    text = " ".join(t for t, _ in parts if t)
    if not all(c in GLYPHS for c in text.upper()) or not lettering(image, parts):
        for size in range(14, 4, -1):
            font = ImageFont.load_default(size=size)
            widths = [math.ceil(font.getlength(t)) for t, _ in parts]
            width = sum(widths) + 4 * (len(parts)-1)
            if width <= 94:
                break
        x = (96-width)//2
        for (t, c), w in zip(parts, widths):
            draw.text((x, 8), t, font=font, fill="#"+c, anchor="lm")
            x += w+4
    out = io.BytesIO()
    image.save(out, format="PNG")
    return out.getvalue(), text, color


def tape_columns(symbols):
    runs = []
    for s in symbols:
        _, text, color = render(s, quotes[s])
        cols = []
        for ch in text:
            cols.extend(bytes.fromhex(GLYPHS[ch]))
            cols.append(0)
        cols.extend([0] * (6 + (-(len(cols)+6)) % 16))
        runs.append([color, cols])
    return runs


def tape_plan(runs):
    from pypixelcolor.commands.send_text import build_text_send_plan
    from pypixelcolor.commands.send_text.encoding import encode_character_block
    data = bytearray([0, 0, 1, 1, 1, 70, 0, 255, 255, 255, 0, 0, 0, 0])
    for color, cols in runs:
        for start in range(0, len(cols), 16):
            block = bytearray()
            for y in range(16):
                bits = 0
                if 0 < y < 15:
                    for x, col in enumerate(cols[start:start+16]):
                        if col & (1 << ((y-1)//2)):
                            bits |= 1 << x
                block.extend(bits.to_bytes(2, 'little'))
            data.extend(encode_character_block(block, 16, bytes.fromhex(color), char_width=16))
            data[0] += 1
    return build_text_send_plan(bytes(data))


async def display():
    global status, frame, current, switch, target, saved_panel
    client = None
    runs = []
    address = last = key = None
    retry = 0
    while True:
        now = time.monotonic()
        good = [s for s in settings["symbols"] if "price" in quotes.get(s, {})]
        if current not in good or (now >= switch and not paused and not settings["scroll"]):
            current = good[(good.index(current)+1) % len(good)] if current in good else next(iter(good), "")
            switch = now + settings["seconds"]
        testing = now < test_until
        q = quotes.get(current, {} if busy or not quotes else {"error": True})
        scroll = settings["scroll"] and bool(current) and not testing
        order = good[good.index(current):]+good[:good.index(current)] if scroll else []
        if paused:
            order = order[:1]
        prices = [(s, quotes[s]["price"], quotes[s].get("pct")) for s in order]
        new = (current, None if scroll else q, testing, scroll, prices)
        if new != key:
            key = new
            png, text, color = render(current, q, testing)
            runs = tape_columns(order)
            frame = dict(runs=runs, image=base64.b64encode(png).decode(), text=text, color=color,
                         symbol=current, test=testing, scrolling=scroll)
        if target != address:
            if client:
                await close(client)
            client, address, last, retry = None, target, None, 0
            status = "Connecting…" if target else "Preview only"
        if address and now >= retry:
            try:
                if not client:
                    status = "Connecting…"
                    client = AsyncClient(address)
                    await asyncio.wait_for(client.connect(), 22)
                    info = client.get_device_info()
                    if (info.width, info.height) != (96, 16):
                        raise ValueError(f"Expected 96 × 16, detected {info.width} × {info.height}")
                    last = applied = None
                if not client._session.is_connected:
                    raise ConnectionError("Panel disconnected")
                if target != address:
                    continue
                if brightness is not None and applied != brightness:
                    level = brightness
                    await asyncio.wait_for(client.set_brightness(level), 10)
                    applied = level
                if key != last and (not busy or testing):
                    op = (client._session.execute_command(tape_plan, runs)
                          if scroll else client.send_image_hex(png.hex(), ".png"))
                    await asyncio.wait_for(op, 15)
                    if address == target and address != saved_panel and address in devices:
                        saved_panel = address
                        persist()
                    status = "Connected · " + devices.get(address, address)
                    last = key
            except Exception as exc:
                status = f"{str(exc) or type(exc).__name__} · Retry in 12s"
                await close(client)
                client, retry = None, time.monotonic()+12
        await asyncio.sleep(.2)


async def close(client):
    try:
        await asyncio.wait_for(client.disconnect(), 5)
    except Exception:
        pass


async def command(data):
    global settings, target, devices, test_until, refresh, current, switch, paused
    global saved_panel, brightness, autorun, update_note, update_ready
    action = data.get("action")
    if action == "scan":
        try:
            found = await BleakScanner.discover(timeout=5)
        except Exception as e:
            raise ValueError("Check Bluetooth in Windows Settings, then scan again. " + str(e)) from e
        devices = {d.address: d.name for d in found if d.name and
                   any(word in d.name.upper() for word in ("LED", "PIXEL", "YF_"))}
        return devices
    if action == "connect":
        if data["id"] and data["id"] not in devices:
            raise ValueError("Scan again")
        target = data["id"]
        if not target:
            saved_panel = ""
            persist()
    elif action == "brightness" and data.get("level") in (10, 25, 50, 75, 100):
        brightness = int(data["level"])
        persist()
    elif action == "autorun" and installed and type(data.get("enabled")) is bool:
        autorun = start_at_login(data["enabled"])
    elif action == "updates":
        try:
            version = await asyncio.to_thread(latest_version)
            update_ready = tuple(map(int, version.split("."))) > tuple(map(int, VERSION.split(".")))
            update_note = "Version "+version+" available." if update_ready else "You have the latest version."
        except Exception:
            update_note = "Could not check GitHub. Try again later."
    elif action == "test":
        test_until = time.monotonic()+8
    elif action == "save":
        updated = validate(data)
        settings = updated
        persist()
        for s in list(quotes):
            if s not in updated["symbols"]:
                del quotes[s]
        switch = time.monotonic()+settings["seconds"]
    elif action == "select" and data["symbol"] in settings["symbols"]:
        current = data["symbol"]
        switch = time.monotonic()+settings["seconds"]
    elif action == "pause":
        paused = not paused
    elif action == "refresh" and not busy:
        refresh = 0
    elif action != "state":
        raise ValueError("Please try again")
    return dict(settings=settings.copy(), quotes=quotes.copy(), status=status, target=target,
                frame=frame, paused=paused, busy=busy, installed=installed, autorun=autorun,
                brightness=brightness, version=VERSION, checked=last_check, saved=bool(saved_panel),
                updateNote=update_note, updateReady=update_ready)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, body, mime, code=200):
        self.send_response(code)
        self.send_header("Content-Type", mime+"; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != "/" or self.headers.get("Host") != host:
            return self.send_error(404)
        self.reply((ROOT/"index.html").read_bytes(), "text/html")

    def do_POST(self):
        if (self.headers.get("Host") != host or self.headers.get("Origin") != "http://"+host
                or self.headers.get("X-Ticker") != "1" or self.path != "/api"):
            return self.send_error(403)
        try:
            n = int(self.headers["Content-Length"])
            if not 0 < n <= 4096:
                raise ValueError()
            data = json.loads(self.rfile.read(n))
            result = asyncio.run_coroutine_threadsafe(command(data), loop).result(20)
            self.reply(json.dumps(result).encode(), "application/json")
        except Exception as exc:
            self.reply(json.dumps({"error": str(exc) or "Request failed"}).encode(), "application/json", 400)


def start(event_loop):
    global settings, target, saved_panel, brightness, host, loop
    try:
        data = json.loads(CONFIG.read_text())
        settings = validate(data)
        if data.get("brightness") in (10, 25, 50, 75, 100):
            brightness = data["brightness"]
        if re.fullmatch(r"(?:[A-Fa-f0-9]{2}:){5}[A-Fa-f0-9]{2}", str(data.get("panel", ""))):
            target = saved_panel = data["panel"]
    except (OSError, ValueError, TypeError, KeyError):
        pass
    loop = event_loop
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    host = "127.0.0.1:%s" % server.server_port
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


if __name__ == "__main__":
    server = start(asyncio.new_event_loop())
    print("Keep this window open. Open http://"+host+" in your browser.", flush=True)
    webbrowser.open("http://"+host)
    loop.create_task(feed())
    loop.run_until_complete(display())
