@echo off
setlocal
cd /d "%~dp0"
py -3.11 -B -m tools.jade_authenticator
if errorlevel 1 pause
