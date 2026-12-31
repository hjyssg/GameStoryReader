@echo off
cd /d "%~dp0"
if exist runtime\pythonw.exe (
    start "" runtime\pythonw.exe -E -s app\monitor.pyw --start
) else (
    start "" pythonw.exe app\monitor.pyw --start
)
