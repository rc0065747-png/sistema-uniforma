@echo off
cd /d "%~dp0"
echo ============================================================================
echo   INICIANDO SERVIDOR WEB - SISTEMA UNIFORMA (EQUIPO 16)
echo   Abra en su navegador: http://127.0.0.1:8000/login
echo ============================================================================
start http://127.0.0.1:8000/login
python run_server.py
pause
