@echo off
rem Cai (hoac go: cai_giu_game.bat go) tac vu giu game chay khi bam X tat Remote Desktop.
net session >nul 2>&1
if errorlevel 1 (
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -ArgumentList '%1' -Verb RunAs"
  exit /b
)
if /i "%1"=="go" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0giu_game_khi_bam_x.ps1" -Go
) else (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0giu_game_khi_bam_x.ps1"
)
pause
