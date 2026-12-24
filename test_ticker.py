import io
import unittest
from unittest.mock import patch
import json
from PIL import Image
from pypixelcolor import DeviceInfo
from pypixelcolor.commands.send_image import send_image_hex
from pypixelcolor.commands.send_text import send_text
import ticker


class TickerTests(unittest.TestCase):
    def test_packets(self):
        info = DeviceInfo(132, "1.0", "1.0", 96, 16, False, 255, 1)
        for pct in (-2.21, 0, 1.5, None):
            png, text, color = ticker.render("RY.TO", dict(price="121.45", pct=pct))
            self.assertEqual(Image.open(io.BytesIO(png)).size, (96, 16))
            self.assertIn("121.45", text)
            self.assertTrue(send_image_hex(png.hex(), ".png", device_info=info).windows)
            self.assertTrue(send_text(text+"   ", animation=1, color=color, speed=70, device_info=info).windows)

    def test_settings(self):
        with self.assertRaises(ValueError):
            ticker.validate(dict(ticker.DEFAULT, symbols=["../foo"]))
        self.assertEqual(ticker.validate(ticker.DEFAULT), ticker.DEFAULT)

    def test_previous_session(self):
        data = dict(meta=dict(regularMarketPrice=105, regularMarketTime=200000,
                              chartPreviousClose=80, gmtoffset=0, symbol="AAPL", currency="USD"),
                    timestamp=[10, 100000, 200000], indicators=dict(quote=[dict(close=[90, 100, 105])]))
        reply = json.dumps(dict(chart=dict(result=[data]))).encode()
        with patch("urllib.request.urlopen", return_value=io.BytesIO(reply)):
            self.assertEqual(ticker.fetch("AAPL")["pct"], 5.0)





class BackgroundTickerTests(unittest.IsolatedAsyncioTestCase):
    async def test_closed_browser_and_refresh(self):
        import asyncio
        from types import SimpleNamespace
        sent = []
        class Panel:
            def __init__(self, address):
                self._session = self
                self.is_connected = True

            async def connect(self):
                pass

            def get_device_info(self):
                return SimpleNamespace(width=96, height=16)

            async def execute_command(self, factory, runs):
                sent.append(factory(runs).windows[0].data)

        prices = {s: dict(price='120.43', pct=-1.25) for s in ticker.DEFAULT['symbols']}
        with patch.object(ticker, 'target', 'simulation'), patch.multiple(ticker, AsyncClient=Panel, quotes=prices.copy(),
                            settings=ticker.DEFAULT.copy(), current='', frame={}, status='',
                            switch=0, refresh=0, busy=False):
            async def cycle():
                with patch.object(ticker, 'fetch', side_effect=lambda s: prices[s].copy()):
                    ticker.refresh = 0
                    work = asyncio.create_task(ticker.feed())
                    await asyncio.sleep(.55)
                    work.cancel()
                    await asyncio.gather(work, return_exceptions=True)
            worker = asyncio.create_task(ticker.display())
            try:
                await cycle()
                self.assertEqual(len(sent), 1)
                self.assertEqual(sent[0][18:20], bytes([1, 1]))
                self.assertEqual(sent[0][19], 1)  # scroll left
                await cycle()
                self.assertEqual(len(sent), 1)
                prices['RY.TO'] = dict(price='123.45', pct=2.0)
                await cycle()
                self.assertEqual(len(sent), 2)
                self.assertNotEqual(sent[0], sent[1])
            finally:
                worker.cancel()
                await asyncio.gather(worker, return_exceptions=True)

    def test_full_watchlist(self):
        symbols = [f'LONGEST{i:03}' for i in range(16)]
        with patch.object(ticker, 'quotes', {s:dict(price='100000.01',pct=-12.34) for s in symbols}):
            runs = ticker.tape_columns(symbols)
            self.assertEqual(len(runs), 16)
            packet = ticker.tape_plan(runs).windows[0].data
            self.assertEqual(packet[15]*36 + 29, len(packet))
            self.assertLessEqual(packet[15], 255)


if __name__ == "__main__":
    unittest.main()
