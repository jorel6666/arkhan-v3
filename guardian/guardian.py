"""
ARKHAN GUARDIAN - Supervisor perpetuo independiente v3.0
=======================================================
Vigila y resucita el servidor llama.cpp de ARKHAN 24/7.
Se ejecuta separado de ARKHAN — si ARKHAN muere, lo revive.
Funciona en Windows y Linux.
"""
import os
import sys
import time
import json
import shutil
import platform
import subprocess
import threading
import psutil
import yaml
from pathlib import Path
from datetime import datetime

# Directorio base: donde esta el proyecto (un nivel arriba de guardian/)
GUARDIAN_DIR = Path(__file__).resolve().parent
PROJECT_DIR = GUARDIAN_DIR.parent

# ── CARGAR CONFIG ─────────────────────────────────────────────────
def load_guardian_config() -> dict:
    """Carga la configuracion desde config.yaml del proyecto."""
    config_path = PROJECT_DIR / "config.yaml"
    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    # Configuracion por defecto si no existe config.yaml
    return {
        "server": {"port": 7777, "executable": "llama-server"},
        "model": {"path": "arkhan_kernel.gguf"},
        "guardian": {
            "check_interval": 30,
            "max_retries": 3,
            "log_directory": "logs",
        },
        "ollama": {"enabled": False, "url": "http://127.0.0.1:11434"},
    }


CONFIG = load_guardian_config()
IS_WINDOWS = platform.system() == "Windows"

# Rutas derivadas de config
PYTHON_EXE = sys.executable
LOG_DIR = PROJECT_DIR / CONFIG.get("guardian", {}).get("log_directory", "logs")
LOG_FILE = LOG_DIR / "guardian.log"
STATE_FILE = GUARDIAN_DIR / "state.json"
SERVER_PORT = CONFIG.get("server", {}).get("port", 7777)
OLLAMA_ENABLED = CONFIG.get("ollama", {}).get("enabled", False)
OLLAMA_URL = CONFIG.get("ollama", {}).get("url", "http://127.0.0.1:11434")
CHECK_INTERVAL = CONFIG.get("guardian", {}).get("check_interval", 30)
MAX_RETRIES = CONFIG.get("guardian", {}).get("max_retries", 3)

# Crear directorio de logs
LOG_DIR.mkdir(parents=True, exist_ok=True)


# ── LOGGER ────────────────────────────────────────────────────────
def log(msg: str, level: str = "INFO"):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    out = f"[{ts}] [{level}] {msg}"
    print(out)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(out + "\n")
    except Exception:
        pass


# ── ESTADO PERSISTENTE ────────────────────────────────────────────
def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def save_state(state: dict):
    try:
        STATE_FILE.write_text(
            json.dumps(state, indent=2, default=str), encoding="utf-8"
        )
    except Exception:
        pass


# ── CHECKS DE SALUD ───────────────────────────────────────────────
def check_llama_server() -> bool:
    """Verifica si el servidor llama.cpp responde en el puerto configurado."""
    try:
        import urllib.request
        with urllib.request.urlopen(
            f"http://localhost:{SERVER_PORT}/health", timeout=5
        ) as r:
            return r.status == 200
    except Exception:
        return False


def check_ollama() -> bool:
    """Verifica si Ollama responde (solo si esta habilitado)."""
    if not OLLAMA_ENABLED:
        return True  # Si no esta habilitado, no es un fallo
    try:
        import urllib.request
        with urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=5) as r:
            return r.status == 200
    except Exception:
        return False


def is_pid_alive(pid: int) -> bool:
    try:
        return psutil.pid_exists(pid) and psutil.Process(pid).status() != psutil.STATUS_ZOMBIE
    except Exception:
        return False


# ── ACCIONES DE REINICIO ──────────────────────────────────────────
def kill_process_by_name(name: str):
    """Mata un proceso por nombre, compatible con Windows y Linux."""
    for proc in psutil.process_iter(["name", "pid"]):
        try:
            if proc.info["name"] and name.lower() in proc.info["name"].lower():
                proc.terminate()
                log(f"Proceso {proc.info['name']} (PID {proc.info['pid']}) terminado", "HEAL")
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass


def restart_ollama() -> bool:
    """Reinicia Ollama (solo si esta habilitado en config)."""
    if not OLLAMA_ENABLED:
        return True

    log("Reiniciando Ollama...", "HEAL")

    # Matar procesos ollama existentes
    kill_process_by_name("ollama")
    time.sleep(3)

    ollama_path = shutil.which("ollama")
    if not ollama_path:
        log("ollama no encontrado en PATH", "ERROR")
        return False

    try:
        kwargs = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
        if IS_WINDOWS:
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP

        proc = subprocess.Popen([ollama_path, "serve"], **kwargs)
        for _ in range(20):
            time.sleep(1)
            if check_ollama():
                log(f"Ollama reiniciado (PID {proc.pid})", "HEAL")
                return True
        log("Ollama arranco pero no responde", "WARN")
        return False
    except Exception as e:
        log(f"Error reiniciando Ollama: {e}", "ERROR")
        return False


def find_server_executable() -> str:
    """Encuentra el ejecutable de llama-server."""
    configured = CONFIG.get("server", {}).get("executable", "llama-server")

    # Ruta absoluta
    if Path(configured).is_absolute() and Path(configured).exists():
        return configured

    # Relativa al proyecto
    candidates = []
    if IS_WINDOWS:
        candidates.append(PROJECT_DIR / f"{configured}.exe")
    candidates.append(PROJECT_DIR / configured)

    for c in candidates:
        if c.exists():
            return str(c)

    # En PATH
    exe_name = f"{configured}.exe" if IS_WINDOWS and not configured.endswith(".exe") else configured
    found = shutil.which(exe_name)
    if found:
        return found

    return configured


def restart_llama_server(state: dict) -> bool:
    """Reinicia el servidor llama.cpp."""
    log("Reiniciando servidor llama.cpp...", "HEAL")

    # Matar instancia anterior si la conocemos
    old_pid = state.get("server_pid")
    if old_pid and is_pid_alive(old_pid):
        try:
            psutil.Process(old_pid).terminate()
            time.sleep(2)
        except Exception:
            pass

    server_exe = find_server_executable()
    model_path_str = CONFIG.get("model", {}).get("path", "arkhan_kernel.gguf")
    model_path = Path(model_path_str)
    if not model_path.is_absolute():
        model_path = PROJECT_DIR / model_path

    if not model_path.exists():
        log(f"Modelo no encontrado: {model_path}", "ERROR")
        return False

    if not Path(server_exe).exists() and not shutil.which(server_exe):
        log(f"llama-server no encontrado: {server_exe}", "ERROR")
        return False

    server_cfg = CONFIG.get("server", {})
    cmd = [
        server_exe,
        "-m", str(model_path),
        "--port", str(SERVER_PORT),
        "-c", str(server_cfg.get("context_size", 8192)),
        "--batch-size", str(server_cfg.get("batch_size", 512)),
        "--ubatch-size", str(server_cfg.get("batch_size", 512)),
        "--n-gpu-layers", str(server_cfg.get("gpu_layers", 0)),
        "--threads", str(server_cfg.get("threads", 4)),
    ]

    try:
        log_out = open(LOG_DIR / "llama_server.log", "a", encoding="utf-8")
        kwargs = {"stdout": log_out, "stderr": log_out}
        if IS_WINDOWS:
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP

        proc = subprocess.Popen(cmd, **kwargs)
        state["server_pid"] = proc.pid
        state["server_started"] = datetime.now().isoformat()
        save_state(state)

        # Esperar a que el servidor responda
        for _ in range(60):
            time.sleep(1)
            if check_llama_server():
                log(f"Servidor llama.cpp reiniciado (PID {proc.pid})", "HEAL")
                return True
            if proc.poll() is not None:
                log(f"Servidor termino inesperadamente (codigo: {proc.returncode})", "ERROR")
                return False

        log("Servidor arranco pero no responde despues de 60s", "WARN")
        return False
    except Exception as e:
        log(f"Error reiniciando servidor: {e}", "ERROR")
        return False


# ── GUARDIAN PRINCIPAL ────────────────────────────────────────────
class ArkhanGuardian:
    def __init__(self):
        self.state = load_state()
        self._running = True
        self._retries = {"server": 0, "ollama": 0}
        self._last_restart = {"server": 0, "ollama": 0}
        self._total_restarts = {"server": 0, "ollama": 0}

        # Limpiar PIDs obsoletos al iniciar
        old_pid = self.state.get("server_pid")
        if old_pid and not is_pid_alive(old_pid):
            log(f"PID anterior {old_pid} ya no existe, limpiando estado", "INFO")
            self.state.pop("server_pid", None)
            save_state(self.state)

    def start(self):
        log("=" * 60)
        log("  ARKHAN GUARDIAN v3.0 - INICIANDO")
        log(f"  Proyecto:   {PROJECT_DIR}")
        log(f"  Python:     {PYTHON_EXE}")
        log(f"  Servidor:   localhost:{SERVER_PORT}")
        log(f"  Ollama:     {'habilitado' if OLLAMA_ENABLED else 'deshabilitado'}")
        log(f"  Check cada: {CHECK_INTERVAL}s")
        log("=" * 60)

        # Asegurarse de que los servicios estan corriendo al inicio
        if OLLAMA_ENABLED and not check_ollama():
            log("Ollama no responde al arrancar Guardian", "HEAL")
            restart_ollama()

        if not check_llama_server():
            log("Servidor llama.cpp no responde al arrancar Guardian", "HEAL")
            restart_llama_server(self.state)

        # Hilo de monitoreo
        t = threading.Thread(target=self._monitor_loop, daemon=False)
        t.start()

        # Hilo de reporte cada 5 minutos
        def _report():
            while self._running:
                time.sleep(300)
                self._print_report()
        threading.Thread(target=_report, daemon=True).start()

        log("Guardian activo. Presiona Ctrl+C para detener.")
        try:
            t.join()
        except KeyboardInterrupt:
            self._running = False
            log("Guardian detenido por el usuario.")

    def _monitor_loop(self):
        while self._running:
            try:
                if OLLAMA_ENABLED:
                    self._check_ollama()
                self._check_server()
            except Exception as e:
                log(f"Error inesperado en monitor: {e}", "ERROR")
            time.sleep(CHECK_INTERVAL)

    def _check_ollama(self):
        alive = check_ollama()
        if alive:
            self._retries["ollama"] = 0
            self.state["ollama_healthy"] = True
        else:
            self._retries["ollama"] += 1
            log(f"Ollama no responde (intento {self._retries['ollama']}/{MAX_RETRIES})", "WARN")
            now = time.time()
            cooldown = 120 if self._retries["ollama"] > MAX_RETRIES else 0
            if now - self._last_restart["ollama"] > cooldown:
                if restart_ollama():
                    self._total_restarts["ollama"] += 1
                    self._last_restart["ollama"] = now
                    self.state["ollama_healthy"] = True
                else:
                    self.state["ollama_healthy"] = False
        save_state(self.state)

    def _check_server(self):
        """Verifica que el servidor llama.cpp este corriendo."""
        alive = check_llama_server()

        # Tambien verificar el PID si lo tenemos
        pid = self.state.get("server_pid")
        pid_alive = is_pid_alive(pid) if pid else False

        if alive:
            self._retries["server"] = 0
            self.state["server_healthy"] = True
            save_state(self.state)
            return

        # Servidor no responde
        if pid_alive and not alive:
            log("Servidor llama.cpp corre pero no responde al health check", "WARN")
            self._retries["server"] += 1
            if self._retries["server"] >= 2:
                log("Forzando reinicio del servidor por falta de respuesta", "HEAL")
                try:
                    psutil.Process(pid).terminate()
                except Exception:
                    pass
                time.sleep(3)
                if restart_llama_server(self.state):
                    self._total_restarts["server"] += 1
        elif not pid_alive and not alive:
            log("Servidor llama.cpp no esta corriendo", "WARN")
            self._retries["server"] += 1
            now = time.time()
            cooldown = 120 if self._retries["server"] > MAX_RETRIES else 10
            if now - self._last_restart["server"] > cooldown:
                if restart_llama_server(self.state):
                    self._total_restarts["server"] += 1
                    self._last_restart["server"] = now

        self.state["server_healthy"] = alive
        save_state(self.state)

    def _print_report(self):
        server_status = "OK" if check_llama_server() else "CAIDO"
        ollama_status = "OK" if check_ollama() else "CAIDO" if OLLAMA_ENABLED else "N/A"
        log("-" * 40)
        log(f"  Reinicios — Servidor: {self._total_restarts['server']}  Ollama: {self._total_restarts['ollama']}")
        log(f"  Servidor: {server_status}  Ollama: {ollama_status}")
        log("-" * 40)


if __name__ == "__main__":
    guardian = ArkhanGuardian()
    guardian.start()
