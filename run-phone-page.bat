@echo off
title Tax News - Phone Page
cd /d "%~dp0"
echo ==========================================
echo  Tax News phone page is running...
echo  On your phone (same Wi-Fi) open:
echo     http://192.168.1.4:8000/app/
echo  If it does not open, run: ipconfig
echo  and use this PC IPv4 address instead.
echo  Close this window to stop the server.
echo ==========================================
python -m http.server 8000
pause
