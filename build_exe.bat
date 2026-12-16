@echo off
cd /d "%~dp0"
echo [LumiDesk] Tek dosya Windows .exe olusturuluyor...
".venv\Scripts\pyinstaller.exe" --noconfirm --clean --onefile --windowed ^
  --name "LumiDesk" ^
  --icon "lumidesk\assets\lumidesk_icon.ico" ^
  --add-data "lumidesk\assets;lumidesk\assets" ^
  --exclude-module fastapi --exclude-module uvicorn --exclude-module starlette --exclude-module pydantic ^
  --exclude-module PySide6.QtWebEngineCore --exclude-module PySide6.QtWebEngineWidgets --exclude-module PySide6.Qt3DCore ^
  --exclude-module PySide6.QtMultimedia --exclude-module PySide6.QtQml --exclude-module PySide6.QtQuick ^
  launcher.py
echo.
echo Tamamlandi! Cikti: dist\LumiDesk.exe
pause
