@echo off
rem Runs SC Mapper from source (no console). The built app is dist\SCMapper\SCMapper.exe.
cd /d "%~dp0"
start "" ".venv\Scripts\pythonw.exe" SCMapper.pyw
