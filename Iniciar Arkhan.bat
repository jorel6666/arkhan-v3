@echo off
title ARKHAN V3 - Modo Soberano
color 0A
cd /d "%~dp0"
echo ========================================
echo    ARKHAN V3 KERNEL - MODO SOBERANO
echo ========================================
echo.

REM Verificar que Python esta instalado
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python no encontrado. Instala Python 3.10+
    pause
    exit /b 1
)

REM Verificar dependencias
python -c "import yaml" >nul 2>&1
if %errorlevel% neq 0 (
    echo [AVISO] Instalando dependencias...
    pip install -r requirements.txt
)

REM Verificar modelo
if not exist "arkhan_kernel.gguf" (
    echo [ERROR] Modelo no encontrado: arkhan_kernel.gguf
    echo         Descargalo de: https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF
    pause
    exit /b 1
)

echo [OK] Verificaciones completadas
echo.
echo Iniciando Arkhan...
echo.
python ARKHAN_V3_KERNEL.py
pause
