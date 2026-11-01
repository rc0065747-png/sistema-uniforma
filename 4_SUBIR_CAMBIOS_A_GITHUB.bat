@echo off
cd /d "%~dp0"
echo ============================================================================
echo   SUBIENDO COMMITS DEL PROYECTO SISTEMA UNIFORMA A GITHUB
echo   Repositorio: https://github.com/rc0065747-png/sistema-uniforma
echo ============================================================================
for /d %%i in ("%LOCALAPPDATA%\GitHubDesktop\app-*") do (
    "%%i\resources\app\git\cmd\git.exe" push -f origin main --tags
)
echo.
echo ============================================================================
echo   LISTO: Revisa https://github.com/rc0065747-png/sistema-uniforma
echo ============================================================================
pause
