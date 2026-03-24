"""
ARKHAN V3 KERNEL - Orquestador Principal
=========================================
Sistema de IA soberano, offline, con memoria vectorial (RAG).
Funciona en Windows y Linux.
"""
import os
import sys
import time
import platform
import subprocess
import shutil
import yaml
import requests
from pathlib import Path

# Directorio base del proyecto (donde esta este archivo)
BASE_DIR = Path(__file__).resolve().parent


def load_config() -> dict:
    """Carga la configuracion desde config.yaml."""
    config_path = BASE_DIR / "config.yaml"
    if not config_path.exists():
        print(f"[ERROR] No se encontro config.yaml en {BASE_DIR}")
        print("        Copia config.yaml y edita las rutas para tu PC.")
        sys.exit(1)
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def resolve_path(path_str: str) -> Path:
    """Resuelve una ruta: si es relativa, la hace relativa a BASE_DIR."""
    p = Path(path_str)
    if p.is_absolute():
        return p
    return BASE_DIR / p


class ArkhanMemory:
    """Memoria vectorial usando ChromaDB para RAG."""

    def __init__(self, config: dict):
        self.enabled = config.get("memory", {}).get("enabled", False)
        self.top_k = config.get("memory", {}).get("top_k", 3)
        self._client = None
        self._conversations = None
        self._dna = None

        if not self.enabled:
            return

        try:
            import chromadb
            persist_dir = resolve_path(
                config["memory"].get("persist_directory", "data/chromadb")
            )
            persist_dir.mkdir(parents=True, exist_ok=True)

            self._client = chromadb.PersistentClient(path=str(persist_dir))
            self._conversations = self._client.get_or_create_collection(
                name=config["memory"].get("collection_name", "arkhan_conversations"),
            )
            self._dna = self._client.get_or_create_collection(
                name=config["memory"].get("dna_collection_name", "arkhan_dna"),
            )
            conv_count = self._conversations.count()
            dna_count = self._dna.count()
            print(f"[MEMORIA] ChromaDB activo: {conv_count} conversaciones, {dna_count} modulos ADN")
        except ImportError:
            print("[AVISO] ChromaDB no instalado. Ejecuta: pip install chromadb")
            print("        La memoria vectorial esta desactivada.")
            self.enabled = False
        except Exception as e:
            print(f"[AVISO] Error inicializando ChromaDB: {e}")
            self.enabled = False

    def search(self, query: str) -> str:
        """Busca fragmentos relevantes en la memoria."""
        if not self.enabled or not self._conversations:
            return ""

        results_parts = []
        try:
            # Buscar en conversaciones
            if self._conversations.count() > 0:
                conv_results = self._conversations.query(
                    query_texts=[query], n_results=min(self.top_k, self._conversations.count())
                )
                if conv_results and conv_results["documents"]:
                    for doc in conv_results["documents"][0]:
                        if doc:
                            results_parts.append(doc)

            # Buscar en ADN
            if self._dna and self._dna.count() > 0:
                dna_results = self._dna.query(
                    query_texts=[query], n_results=min(self.top_k, self._dna.count())
                )
                if dna_results and dna_results["documents"]:
                    for doc in dna_results["documents"][0]:
                        if doc:
                            results_parts.append(doc)
        except Exception as e:
            print(f"[AVISO] Error buscando en memoria: {e}")

        if not results_parts:
            return ""

        context = "\n---\n".join(results_parts)
        return f"\n[Contexto recuperado de memoria]:\n{context}\n"

    def save_conversation(self, user_msg: str, assistant_msg: str):
        """Guarda un par de conversacion en la memoria vectorial."""
        if not self.enabled or not self._conversations:
            return
        try:
            doc_id = f"conv_{int(time.time())}_{hash(user_msg) % 10000}"
            self._conversations.add(
                documents=[f"Usuario: {user_msg}\nArkhan: {assistant_msg}"],
                ids=[doc_id],
                metadatas=[{"timestamp": time.time(), "type": "conversation"}],
            )
        except Exception as e:
            print(f"[AVISO] Error guardando en memoria: {e}")


class ArkhanKernel:
    """Orquestador principal de Arkhan V3."""

    def __init__(self):
        self.config = load_config()
        self.server_process = None
        self.memory = ArkhanMemory(self.config)
        self.conversation_history = []

        # Resolver rutas
        self.model_path = resolve_path(self.config["model"]["path"])
        server_cfg = self.config["server"]
        self.server_executable = self._find_server_executable(
            server_cfg.get("executable", "llama-server")
        )
        self.server_port = server_cfg.get("port", 7777)
        self.server_url = f"http://localhost:{self.server_port}"
        self.startup_timeout = server_cfg.get("startup_timeout", 60)

        # Parametros del modelo
        self.system_prompt = self.config.get("system", {}).get(
            "system_prompt", "Eres Arkhan V3."
        )
        self.max_tokens = self.config.get("system", {}).get("max_tokens", 500)
        self.temperature = self.config.get("system", {}).get("temperature", 0.7)

    def _find_server_executable(self, configured_path: str) -> Path:
        """Encuentra el ejecutable de llama-server, adaptandose al OS."""
        p = Path(configured_path)
        if p.is_absolute() and p.exists():
            return p

        is_windows = platform.system() == "Windows"

        # Intentar rutas relativas al proyecto
        candidates = []
        if is_windows:
            candidates.append(BASE_DIR / f"{configured_path}.exe")
            candidates.append(BASE_DIR / configured_path)
        else:
            candidates.append(BASE_DIR / configured_path)

        for c in candidates:
            if c.exists():
                return c

        # Intentar encontrarlo en PATH
        exe_name = configured_path
        if is_windows and not configured_path.endswith(".exe"):
            exe_name = f"{configured_path}.exe"
        found = shutil.which(exe_name)
        if found:
            return Path(found)

        return resolve_path(configured_path)

    def validate(self) -> bool:
        """Valida que los componentes necesarios existan."""
        ok = True

        if not self.model_path.exists():
            print(f"[ERROR] Modelo no encontrado: {self.model_path}")
            print("        Descargalo de: https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF")
            print(f"        y colocalo en: {self.model_path}")
            ok = False

        if not self.server_executable.exists():
            print(f"[ERROR] llama-server no encontrado: {self.server_executable}")
            print("        Descargalo de: https://github.com/ggerganov/llama.cpp/releases")
            if platform.system() == "Windows":
                print("        Busca el archivo llama-server.exe en el release para Windows")
            else:
                print("        Compila llama.cpp o descarga el binario para tu sistema")
            ok = False

        return ok

    def _check_server_health(self) -> bool:
        """Verifica si el servidor llama.cpp esta respondiendo."""
        try:
            r = requests.get(f"{self.server_url}/health", timeout=3)
            return r.status_code == 200
        except Exception:
            return False

    def start_server(self) -> bool:
        """Inicia el servidor llama.cpp con health check real."""
        if self._check_server_health():
            print(f"[OK] Servidor ya esta corriendo en {self.server_url}")
            return True

        print(f"[...] Iniciando servidor llama.cpp en puerto {self.server_port}...")
        print(f"      Modelo: {self.model_path.name}")

        server_cfg = self.config["server"]
        cmd = [
            str(self.server_executable),
            "-m", str(self.model_path),
            "--port", str(self.server_port),
            "-c", str(server_cfg.get("context_size", 8192)),
            "--batch-size", str(server_cfg.get("batch_size", 512)),
            "--ubatch-size", str(server_cfg.get("batch_size", 512)),
            "--n-gpu-layers", str(server_cfg.get("gpu_layers", 0)),
            "--threads", str(server_cfg.get("threads", 4)),
        ]

        try:
            log_dir = resolve_path(
                self.config.get("guardian", {}).get("log_directory", "logs")
            )
            log_dir.mkdir(parents=True, exist_ok=True)
            log_file = open(log_dir / "llama_server.log", "a", encoding="utf-8")

            kwargs = {"stdout": log_file, "stderr": log_file}
            if platform.system() == "Windows":
                kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP

            self.server_process = subprocess.Popen(cmd, **kwargs)
        except FileNotFoundError:
            print(f"[ERROR] No se pudo ejecutar: {self.server_executable}")
            print("        Verifica que el archivo existe y tiene permisos de ejecucion.")
            return False
        except Exception as e:
            print(f"[ERROR] Error al iniciar servidor: {e}")
            return False

        # Health check con polling
        print(f"[...] Esperando que el servidor inicie (max {self.startup_timeout}s)...")
        start_time = time.time()
        while time.time() - start_time < self.startup_timeout:
            if self.server_process.poll() is not None:
                print(f"[ERROR] El servidor termino inesperadamente (codigo: {self.server_process.returncode})")
                print("        Revisa el log en: logs/llama_server.log")
                return False
            if self._check_server_health():
                elapsed = time.time() - start_time
                print(f"[OK] Servidor listo en {elapsed:.1f}s")
                return True
            time.sleep(1)

        print(f"[ERROR] Timeout: el servidor no respondio en {self.startup_timeout}s")
        print("        Revisa el log en: logs/llama_server.log")
        self.server_process.terminate()
        return False

    def _build_prompt(self, user_input: str, rag_context: str = "") -> str:
        """Construye el prompt completo con historial y contexto RAG."""
        parts = [f"<|im_start|>system\n{self.system_prompt}"]

        if rag_context:
            parts.append(rag_context)

        parts.append("<|im_end|>")

        # Incluir historial reciente (ultimas 5 interacciones)
        for entry in self.conversation_history[-5:]:
            parts.append(f"<|im_start|>user\n{entry['user']}<|im_end|>")
            parts.append(f"<|im_start|>assistant\n{entry['assistant']}<|im_end|>")

        parts.append(f"<|im_start|>user\n{user_input}<|im_end|>")
        parts.append("<|im_start|>assistant\n")

        return "\n".join(parts)

    def query(self, prompt: str) -> str:
        """Envia una consulta al servidor con RAG y manejo de errores."""
        rag_context = self.memory.search(prompt)
        full_prompt = self._build_prompt(prompt, rag_context)

        url = f"{self.server_url}/completion"
        payload = {
            "prompt": full_prompt,
            "n_predict": self.max_tokens,
            "temperature": self.temperature,
            "stop": ["<|im_end|>", "<|im_start|>"],
        }

        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = requests.post(url, json=payload, timeout=120)
                response.raise_for_status()
                content = response.json().get("content", "").strip()

                self.conversation_history.append({"user": prompt, "assistant": content})
                self.memory.save_conversation(prompt, content)

                return content
            except requests.exceptions.ConnectionError:
                if attempt < max_retries - 1:
                    print(f"[AVISO] Servidor no responde, reintentando ({attempt + 1}/{max_retries})...")
                    time.sleep(2)
                else:
                    return "[ERROR] No se pudo conectar al servidor. Verifica que esta corriendo."
            except requests.exceptions.Timeout:
                return "[ERROR] Timeout: la respuesta tardo demasiado. Intenta con una pregunta mas corta."
            except Exception as e:
                return f"[ERROR] {e}"

        return "[ERROR] No se pudo obtener respuesta despues de varios intentos."

    def run(self):
        """Bucle principal de Arkhan."""
        print("=" * 60)
        print("    ARKHAN V3 KERNEL - MODO SOBERANO")
        print("=" * 60)

        if not self.validate():
            print("\n[!] Corrige los errores anteriores antes de continuar.")
            sys.exit(1)

        if not self.start_server():
            print("\n[!] No se pudo iniciar el servidor. Abortando.")
            sys.exit(1)

        print(f"\nArkhan V3 esta despierto y listo.")
        print(f"API: {self.server_url}")
        print(f"Memoria: {'ACTIVA' if self.memory.enabled else 'DESACTIVADA'}")
        print("Escribe 'salir' para terminar.\n")

        try:
            while True:
                try:
                    user_input = input("Tu> ")
                except EOFError:
                    break

                if not user_input.strip():
                    continue
                if user_input.strip().lower() in ("salir", "exit", "quit"):
                    break

                print("\nArkhan> ", end="", flush=True)
                response = self.query(user_input)
                print(f"{response}\n")
        except KeyboardInterrupt:
            print("\n\nInterrumpido por el usuario.")
        finally:
            self._cleanup()

    def _cleanup(self):
        """Limpia procesos al salir."""
        if self.server_process and self.server_process.poll() is None:
            print("[...] Deteniendo servidor...")
            self.server_process.terminate()
            try:
                self.server_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.server_process.kill()
            print("[OK] Servidor detenido.")


if __name__ == "__main__":
    kernel = ArkhanKernel()
    kernel.run()
