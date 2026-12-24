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


if __name__ == "__main__":
    unittest.main()
