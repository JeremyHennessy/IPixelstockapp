Unicode true
!include "MUI2.nsh"
!include "x64.nsh"
Name "Market Tape"
OutFile "MarketTape-Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\MarketTape"
RequestExecutionLevel user
SetCompressor /SOLID lzma
!define MUI_ICON "MarketTape.ico"
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "Set up Market Tape"
!define MUI_WELCOMEPAGE_TEXT "Install the stock ticker for your 96 x 16 iPixel Color sign.$\r$\n$\r$\nPlug in the sign, turn on Bluetooth on this PC and close iPixel Color on your phone.$\r$\n$\r$\nSetup adds desktop and Start menu shortcuts. No other software is required."
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_FUNCTION LaunchTicker
!define MUI_FINISHPAGE_RUN_TEXT "Open Market Tape"
!define MUI_FINISHPAGE_TEXT "Click Finish to open the dashboard. Choose Find my panel and select your LED sign.$\r$\n$\r$\nAfter setup you can close the browser. Keep this PC awake. Double-click the green arrow by the clock to reopen the dashboard."
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\MarketTape"
VIProductVersion "1.0.0.0"
VIAddVersionKey "ProductName" "Market Tape"
VIAddVersionKey "FileDescription" "Market Tape for iPixel Color"
VIAddVersionKey "FileVersion" "1.0.0"
VIAddVersionKey "LegalCopyright" "Market Tape contributors"
!macro CheckRunning
 System::Call 'kernel32::OpenMutexW(i 0x100000, i 0, w "Local\MarketTapeIPixel") p.r0'
 ${If} $0 != 0
   System::Call 'kernel32::CloseHandle(p r0)'
   MessageBox MB_OK "Market Tape is running. Right-click its icon by the clock and select Quit Market Tape, then start setup again." /SD IDOK
   Abort
 ${EndIf}
!macroend
Function .onInit
 ${IfNot} ${RunningX64}
   MessageBox MB_OK "Market Tape requires 64-bit Windows." /SD IDOK
   Abort
 ${EndIf}
 !insertmacro CheckRunning
FunctionEnd
Function un.onInit
 !insertmacro CheckRunning
FunctionEnd
Section
 SetOutPath "$INSTDIR"
 File "MarketTape.ico"
 File "desktop.py"
 File "ticker.py"
 File "index.html"
 File "README.md"
 File /r "runtime"
 WriteUninstaller "$INSTDIR\Uninstall.exe"
 CreateShortcut "$DESKTOP\Market Tape.lnk" "$INSTDIR\runtime\pythonw.exe" '"$INSTDIR\desktop.py"' "$INSTDIR\MarketTape.ico"
 CreateShortcut "$SMPROGRAMS\Market Tape.lnk" "$INSTDIR\runtime\pythonw.exe" '"$INSTDIR\desktop.py"' "$INSTDIR\MarketTape.ico"
 WriteRegStr HKCU "${KEY}" "DisplayName" "Market Tape"
 WriteRegStr HKCU "${KEY}" "DisplayVersion" "1.0.0"
 WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\MarketTape.ico"
 WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
SectionEnd
Section "Uninstall"
 DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "MarketTape"
 DeleteRegKey HKCU "${KEY}"
 Delete "$DESKTOP\Market Tape.lnk"
 Delete "$SMPROGRAMS\Market Tape.lnk"
 Delete "$INSTDIR\MarketTape.ico"
 Delete "$INSTDIR\desktop.py"
 Delete "$INSTDIR\ticker.py"
 Delete "$INSTDIR\index.html"
 Delete "$INSTDIR\README.md"
 Delete "$INSTDIR\Uninstall.exe"
 RMDir /r "$INSTDIR\runtime"
 RMDir /r "$INSTDIR\__pycache__"
 RMDir "$INSTDIR"
SectionEnd
Function LaunchTicker
 Exec '"$INSTDIR\runtime\pythonw.exe" "$INSTDIR\desktop.py"'
FunctionEnd
