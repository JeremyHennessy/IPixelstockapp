# Market Tape for Windows

[Download MarketTape-Setup.exe](https://github.com/JeremyHennessy/IPixelstockapp/releases/latest/download/MarketTape-Setup.exe) · [Web version](https://jeremyhennessy.github.io/IPixelstockapp/)

## First use

1. On a Bluetooth-enabled Windows 10 or 11 x64 PC, run **MarketTape-Setup.exe**. Follow the prompts and click **Finish**. The installer includes the runtime. It is unsigned.
2. Plug in the 96 × 16 iPixel Color sign. Turn on Bluetooth in Windows Settings. Close iPixel Color on the phone and disconnect any previous ticker.
3. Click **Find my panel**, then click the matching LED name. After connection, click **Test pattern**. Look for PIXEL 96x16 OK for eight seconds.
4. Use **Add stock** for US symbols such as MSFT or Canadian symbols such as TD.TO. The watchlist saves automatically. Choose **Continuous right to left** to loop the list, or **Colour cards** for one stock at a time.

## Background updates

Close the dashboard tab and leave the PC awake, online, signed in and near the panel. The phone can be locked or off. Double-click the green icon near the clock or open the desktop shortcut to return. Right-click the icon and choose **Quit Market Tape** to stop. Windows may hide the icon under the up arrow.

Turn on **Start with Windows** for automatic launch when you sign in. After a successful transmission the app remembers the panel and retries the connection. **Disconnect** forgets the sign. The browser version requires an active page and has a separate watchlist.

## Maintenance

Click **Check for updates** in App settings. When an update is available, download it, quit Market Tape by the clock and run the installer. Watchlist and device preferences stay in .ipixel-stock.json in your Windows home folder. Uninstall through Settings → Apps. Preferences remain for a future reinstall.

If no panel appears, disconnect other controllers, restart the sign and scan again. If the dashboard will not open, check %LOCALAPPDATA%\MarketTape\startup-error.txt. The app sends selected symbols to Yahoo Finance every two minutes. Quotes may be delayed or from an earlier session. The sign may retain old prices when disconnected. The website uses TradingView. The Windows version only contacts GitHub for updates when requested.

## Development

Use Python 3.12 and install requirements.txt. Run python -m unittest and python ticker.py for the development dashboard. The installed desktop.py adds a Windows tray icon and single-instance control. The app serves the dashboard on a random loopback port. The Windows workflow packages the embedded interpreter, runs software tests and checks the installed application. A physical Bluetooth test is separate. Release tags and installer versions must agree before publishing.
