@echo off
:: Galaxy AT Tool - WiFi ADB Auto-Connect
:: Double-click this whenever you need ADB over WiFi
:: Uses Android 13 Wireless Debugging (random port)

set ADB=C:\Users\visha\AppData\Local\Android\Sdk\platform-tools\adb.exe
set PHONE_IP=10.46.18.218

echo.
echo ========================================
echo  Galaxy AT Tool - WiFi ADB Connect
echo ========================================
echo.
echo Your phone IP: %PHONE_IP%
echo.
echo Check your phone:
echo   Settings ^> Developer Options ^> Wireless Debugging
echo   The "IP address ^& Port" shown there (e.g. 10.46.18.218:XXXXX)
echo.
set /p PORT=Enter the PORT number shown on phone: 

echo.
echo Connecting to %PHONE_IP%:%PORT% ...
%ADB% connect %PHONE_IP%:%PORT%

echo.
%ADB% devices
echo.
echo If "connected" shows above, ADB is ready!
echo You can now run commands against your phone over WiFi.
echo.
pause
