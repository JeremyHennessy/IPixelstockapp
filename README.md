# Market Tape for iPixel Color

A local stock ticker for a 96 × 16 Bluetooth LE panel. The connected device supplies the quotes. The panel receives the display over Bluetooth.

## Background updates

Open [Market Tape on GitHub Pages](https://jeremyhennessy.github.io/IPixelstockapp/) for direct Bluetooth control in supported browsers. This uses delayed TradingView data and stores settings in that browser. A locked phone may suspend the page. Closing it stops new quote requests.

For prices that update independently of the phone or browser, use the Windows app below. Connect from the PC instead of the phone. Add the stocks in the PC dashboard once. These watchlists are separate. Select **Continuous right to left**, wait for the first transmission and minimize the console. You can close the browser tab and lock your phone. Keep the PC awake, online, in Bluetooth range and signed in. The console prints the local URL to reopen the dashboard. Closing it stops the updater.

Continuous mode sends the watchlist as a single scrolling program. A price change can restart it. The display may retain old values after disconnection. Check the dashboard for quote dates. Use Test pattern to check compatibility. No physical panel test has been performed here.

## Windows quick start

1. Extract the full portable Windows x64 ZIP to a folder. Keep the runtime folder beside Start Ticker.cmd. If you downloaded the GitHub source instead, install Python 3.12 x64 with the Windows launcher first. The source launcher installs dependencies into .venv.
2. Power the sign as indicated on its box (5 V / 2 A). Turn on Bluetooth on the computer. Disconnect the phone app and fully close it.
3. Double-click **Start Ticker.cmd**. Keep the console open. If the browser does not open, copy the local address printed there.
4. Click **Find panel**, then choose your sign by name and address. Wait for the send status. Click **Test pattern**. Look for PIXEL 96x16 OK for eight seconds. The ticker resumes automatically.
5. Add symbols such as MSFT, TD.TO or SHOP.TO. Click a symbol to show it and pause rotation to hold it. To remove the last default, add a replacement first. Choose continuous scrolling or colour cards. In continuous mode Loop one stock repeats just the selected symbol.

Keep the computer awake and nearby. Close the console to stop updates. The last value can remain on the panel after disconnect. Select the panel again each time you start. Watchlist and display preferences are stored in .ipixel-stock.json in your home directory.

## What to expect

- Up to 16 symbols. In the Windows version Yahoo Finance receives your tickers through its unofficial chart endpoint. No API key. Latest reported regular-session prices may be delayed or from a prior session. The dashboard shows local quote timestamps and native currencies. The sign shows price in the listing currency and daily percentage change when available. No currency conversion.
- Requests repeat every two minutes. Failed quotes are skipped. If all fail, check connectivity and ticker spelling, then refresh. Rate limits and endpoint changes can interrupt service. Intended for personal display.
- Scrolling uses a continuous right-to-left bitmap stream with a separate colour for each stock. The preview approximates motion. Time per stock applies only to cards.
- Bluetooth support uses the community pypixelcolor library. Firmware compatibility needs a physical test. Scanning lists devices whose names include LED, PIXEL or YF_. If missing, check the phone is disconnected, restart the sign and scan again. If the device reports the wrong dimensions the app refuses to display. No saved slots are requested.

## Development

Use Python 3.12. Run python -m pip install -r requirements.txt, python -m unittest and python ticker.py. The local server uses a random port on 127.0.0.1. Tests construct actual library image and text packets without radio hardware. The portable distribution includes the CPython 3.12.10 embeddable Windows x64 runtime and Windows packages with their licences. The repository contains source only.
