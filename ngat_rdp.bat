@echo off
rem Thoat Remote Desktop ma phien Windows van chay (khong khoa man hinh), de tool cau tiep.
rem Bam X de dong Remote Desktop thi Windows khoa phien: game bi den, tool tam dung.
net session >nul 2>&1
if errorlevel 1 (
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
for /f %%s in ('powershell -NoProfile -Command "(Get-Process -Id $PID).SessionId"') do (
  %windir%\System32\tscon.exe %%s /dest:console
)
