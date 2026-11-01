@echo off
cd /d "%~dp0"
echo ============================================================================
echo   VERIFICACION DE LAS 7 TABLAS EN UNIFORMADB (EQUIPO 16)
echo ============================================================================
python database\init_db.py
pause
