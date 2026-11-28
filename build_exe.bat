@echo off
REM Compila SADE-Pak-Updater.exe (necesita Python 3.8+ en Windows)
REM Builds SADE-Pak-Updater.exe (needs Python 3.8+ on Windows)
python -m pip install --upgrade pyinstaller tkinterdnd2 || goto :error
python -m PyInstaller --noconfirm --onefile --windowed --collect-all tkinterdnd2 --name SADE-Pak-Updater SADE-Pak-Updater.pyw || goto :error
echo.
echo Listo / Done: dist\SADE-Pak-Updater.exe
pause
exit /b 0
:error
echo Error al compilar / Build failed.
pause
exit /b 1
