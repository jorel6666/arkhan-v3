@echo off
title ARKHAN V3 GOD MODE
color 0A
echo ========================================
echo    ?? ARKHAN V3 KERNEL - GOD MODE ??
echo ========================================
echo.
echo Verificando memoria virtual...
echo Configurado: 32GB Swap en D:\
echo.
echo Iniciando servidor neuronal...
start /B llama-server.exe -m arkhan_kernel.gguf --port 7777 -c 8192 --batch-size 512 --ubatch-size 512 --n-gpu-layers 0 --threads 4 --low-vram
timeout /t 3 >nul
echo.
echo ? Servidor listo en http://localhost:7777
echo.
echo Para usar Arkhan, ejecuta: python ARKHAN_V3_KERNEL.py
echo.
cmd /k
