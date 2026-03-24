#!/bin/bash
# ============================================================
# ARKHAN V3 - Lanzador para Linux/Mac
# ============================================================
# Uso: ./iniciar_arkhan.sh
# ============================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

echo "========================================"
echo "   ARKHAN V3 KERNEL - MODO SOBERANO"
echo "========================================"
echo ""

# Verificar Python
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python3 no encontrado. Instala Python 3.10+"
    exit 1
fi

# Verificar dependencias
if ! python3 -c "import yaml" 2>/dev/null; then
    echo "[AVISO] Dependencias no instaladas. Instalando..."
    pip3 install -r requirements.txt
fi

# Verificar modelo
if [ ! -f "arkhan_kernel.gguf" ]; then
    echo "[ERROR] Modelo no encontrado: arkhan_kernel.gguf"
    echo "        Descargalo de: https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF"
    echo "        y colocalo en: $SCRIPT_DIR/"
    exit 1
fi

# Verificar llama-server
if [ ! -f "llama-server" ] && ! command -v llama-server &> /dev/null; then
    echo "[ERROR] llama-server no encontrado"
    echo "        Descargalo de: https://github.com/ggerganov/llama.cpp/releases"
    echo "        o compilalo desde el codigo fuente"
    exit 1
fi

echo "[OK] Todas las verificaciones pasaron"
echo ""
echo "Iniciando Arkhan..."
echo ""

python3 ARKHAN_V3_KERNEL.py
