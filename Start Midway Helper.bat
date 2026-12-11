@echo off
title Midway Run Helper
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0app\server.ps1"
pause
