@echo off
rem Double-click to start KhudTaxBharo and open it in your browser.
title KhudTaxBharo
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" -OpenBrowser
if errorlevel 1 pause
