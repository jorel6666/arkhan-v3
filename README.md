# ARKHAN V3 - IA Soberana Offline

Sistema de inteligencia artificial **100% offline**, optimizado para hardware limitado (2.6 GB RAM), con memoria vectorial (RAG) y auto-monitoreo.

## Arquitectura

```
[Usuario] --> Iniciar Arkhan.bat / iniciar_arkhan.sh
                    |
            ARKHAN_V3_KERNEL.py (Orquestador)
                    |
        +-----------+-----------+
        |                       |
  llama-server             ChromaDB
  (Qwen GGUF)          (Memoria RAG)
        |                       |
   Puerto 7777          data/chromadb/
```

- **Cerebro:** Qwen2.5-Coder-1.5B (GGUF, ~562 MB)
- **Motor:** llama.cpp (inferencia CPU optimizada)
- **Memoria:** ChromaDB (RAG con conversaciones + modulos ADN)
- **Guardian:** Monitor de salud que reinicia servicios caidos

## Requisitos

- Python 3.10 o superior
- 2.6 GB RAM minimo (recomendado: 4 GB + swap)
- ~2 GB espacio en disco (codigo + modelo)
- Windows 10/11 o Linux

## Instalacion

### 1. Clonar el repositorio

```bash
git clone https://github.com/jorel6666/arkhan-v3.git
cd arkhan-v3
```

### 2. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 3. Descargar el modelo

Descarga el modelo Qwen2.5-Coder-1.5B-Instruct en formato GGUF:

- Ve a [Hugging Face](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF)
- Descarga el archivo `qwen2.5-coder-1.5b-instruct-q4_k_m.gguf` (~562 MB)
- Renombralo a `arkhan_kernel.gguf` y colocalo en la raiz del proyecto

### 4. Descargar llama-server

- Ve a [llama.cpp Releases](https://github.com/ggerganov/llama.cpp/releases)
- Descarga el binario para tu sistema:
  - **Windows:** `llama-server.exe`
  - **Linux:** `llama-server` (o compila desde el codigo fuente)
- Colocalo en la raiz del proyecto

### 5. Configurar (opcional)

Edita `config.yaml` para ajustar:
- Rutas del modelo y servidor
- Puerto del servidor (default: 7777)
- Numero de threads (ajusta segun tu CPU)
- Activar/desactivar memoria ChromaDB
- Configurar Ollama como alternativa

### 6. Ejecutar

**Windows:**
```
Iniciar Arkhan.bat
```

**Linux/Mac:**
```bash
chmod +x iniciar_arkhan.sh
./iniciar_arkhan.sh
```

**O directamente con Python:**
```bash
python ARKHAN_V3_KERNEL.py
```

## Estructura del Proyecto

```
arkhan-v3/
├── ARKHAN_V3_KERNEL.py        # Orquestador principal (kernel + RAG)
├── config.yaml                # Configuracion centralizada
├── requirements.txt           # Dependencias Python
├── Iniciar Arkhan.bat         # Lanzador Windows
├── iniciar_arkhan.sh          # Lanzador Linux/Mac
├── ingest_dna.py              # Script para cargar modulos ADN en ChromaDB
├── guardian/
│   ├── guardian.py            # Monitor de salud (reinicio automatico)
│   ├── iniciar_guardian.bat   # Lanzador del guardian (Windows)
│   └── state.json             # Estado persistente del guardian
├── data/
│   ├── raw/
│   │   └── arkhan_architecture_dna.jsonl  # Modulos de ADN
│   └── chromadb/              # Base de datos vectorial (auto-generada)
└── logs/                      # Logs del sistema (auto-generado)
```

## Cargar Modulos de ADN en Memoria

Para que Arkhan pueda usar RAG con los modulos de arquitectura:

```bash
python ingest_dna.py
```

Esto carga los modulos desde `data/raw/arkhan_architecture_dna.jsonl` en ChromaDB.

## Guardian (Monitor de Salud)

El Guardian vigila que el servidor llama.cpp este corriendo y lo reinicia si se cae:

**Windows:**
```
guardian\iniciar_guardian.bat
```

**Linux:**
```bash
python guardian/guardian.py
```

## Configuracion de Swap (para PCs con poca RAM)

Si tu PC tiene 2.6 GB de RAM, necesitas configurar swap:

**Windows (PowerShell como Admin):**
```powershell
wmic pagefileset where name="D:\\pagefile.sys" set InitialSize=16384,MaximumSize=32768
```

**Linux:**
```bash
sudo fallocate -l 16G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

## Licencia

MIT
