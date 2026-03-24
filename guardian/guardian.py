"""
ARKHAN GUARDIAN - Supervisor perpetuo independiente v2.0
Vigila y resucita TODOS los componentes de ARKHAN 24/7.
Se ejecuta separado de ARKHAN — si ARKHAN muere, lo revive.

Paths reales detectados:
  ARKHAN core: D:\ARKHAN\arkhan
  Dashboard:   http://localhost:7000
  Ollama:      http://127.0.0.1:11434
"""
import os
import sys
import time
import json
import shutil
import socket
import subprocess
import threading
import psutil
from pathlib import Path
from datetime import datetime

# ── CONFIG ────────────────────────────────────────────────────────
ARKHAN_DIR   = r"D:\ARKHAN\arkhan"
PYTHON_EXE   = sys.executable
LOG_FILE     = r"D:\ARKHAN_SISTEMA\logs\guardian.log"
STATE_FILE   = r"D:\ARKHAN_SISTEMA\guardian\state.json"
DASHBOARD_PORT = 7000
OLLAMA_URL     = "http://127.0.0.1:11434"
CHECK_INTERVAL = 30  # segundos entre checks
MAX_RETRIES    = 3   # intentos antes de esperar más

# ── LOGGER ────────────────────────────────────────────────────────
def log(msg: str, level: str = "INFO"):
    ts  = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    out = f"[{ts}] [{level}] {msg}"
    print(out)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(out + "\n")
    except Exception:
        pass


# ── ESTADO PERSISTENTE ────────────────────────────────────────────
def load_state() -> dict:
    if Path(STATE_FILE).exists():
        try:
            return json.loads(Path(STATE_FILE).read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}

def save_state(state: dict):
    Path(STATE_FILE).write_text(
        json.dumps(state, indent=2, default=str), encoding="utf-8"
    )


# ── CHECKS DE SALUD ───────────────────────────────────────────────
def check_ollama() -> bool:
    try:
        import urllib.request
        with urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=5) as r:
            return r.status == 200
    except Exception:
        return False

def check_dashboard() -> bool:
    try:
        conn = socket.create_connection(("127.0.0.1", DASHBOARD_PORT), timeout=3)
        conn.close()
        return True
    except Exception:
        return False

def is_pid_alive(pid: int) -> bool:
    try:
        return psutil.pid_exists(pid) and psutil.Process(pid).status() != psutil.STATUS_ZOMBIE
    except Exception:
        return False


# ── ACCIONES DE REINICIO ──────────────────────────────────────────
def restart_ollama() -> bool:
    log("Reiniciando Ollama...", "HEAL")

    # Matar procesos ollama existentes
    for proc_name in ("ollama.exe", "ollama_llama_server.exe"):
        try:
            subprocess.run(
                ["taskkill", "/F", "/IM", proc_name],
                capture_output=True, timeout=5
            )
        except Exception:
            pass

    time.sleep(3)

    ollama_path = shutil.which("ollama")
    if not ollama_path:
        log("ollama no encontrado en PATH", "ERROR")
        return False

    try:
        proc = subprocess.Popen(
            [ollama_path, "serve"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
        )
        # Esperar hasta 20s
        for _ in range(20):
            time.sleep(1)
            if check_ollama():
                log(f"Ollama reiniciado (PID {proc.pid}) ✓", "HEAL")
                return True
        log("Ollama arrancó pero no responde", "WARN")
        return False
    except Exception as e:
        log(f"Error reiniciando Ollama: {e}", "ERROR")
        return False


def restart_arkhan(state: dict) -> bool:
    log("Reiniciando ARKHAN...", "HEAL")

    # Matar instancia anterior si la conocemos
    old_pid = state.get("arkhan_pid")
    if old_pid and is_pid_alive(old_pid):
        try:
            psutil.Process(old_pid).terminate()
            time.sleep(2)
        except Exception:
            pass

    # Verificar que Ollama está vivo antes de arrancar ARKHAN
    if not check_ollama():
        log("Ollama caído — reiniciando primero", "WARN")
        if not restart_ollama():
            log("No se pudo levantar Ollama — abortando reinicio de ARKHAN", "ERROR")
            return False
        time.sleep(3)

    main_py = Path(ARKHAN_DIR) / "main.py"
    if not main_py.exists():
        log(f"main.py no encontrado en {ARKHAN_DIR}", "ERROR")
        return False

    try:
        log_out = open(r"D:\ARKHAN_SISTEMA\logs\arkhan_stdout.log", "a")
        proc = subprocess.Popen(
            [PYTHON_EXE, str(main_py)],
            cwd=ARKHAN_DIR,
            stdout=log_out,
            stderr=log_out,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
        )
        state["arkhan_pid"] = proc.pid
        state["arkhan_started"] = datetime.now().isoformat()
        save_state(state)
        log(f"ARKHAN reiniciado (PID {proc.pid}) ✓", "HEAL")
        return True
    except Exception as e:
        log(f"Error reiniciando ARKHAN: {e}", "ERROR")
        return False


# ── GUARDIAN PRINCIPAL ────────────────────────────────────────────
class ArkhanGuardian:
    def __init__(self):
        self.state        = load_state()
        self._running     = True
        self._retries     = {"ollama": 0, "arkhan": 0}
        self._last_restart = {"ollama": 0, "arkhan": 0}
        self._total_restarts = {"ollama": 0, "arkhan": 0}

    def start(self):
        log("=" * 60)
        log("  ARKHAN GUARDIAN v2.0 — INICIANDO")
        log(f"  ARKHAN dir: {ARKHAN_DIR}")
        log(f"  Python:     {PYTHON_EXE}")
        log(f"  Check cada: {CHECK_INTERVAL}s")
        log("=" * 60)

        # Asegurarse de que los procesos clave estén corriendo al inicio
        if not check_ollama():
            log("Ollama no responde al arrancar Guardian — iniciando...", "HEAL")
            restart_ollama()

        if not check_dashboard():
            log("Dashboard no responde al arrancar Guardian — iniciando ARKHAN...", "HEAL")
            restart_arkhan(self.state)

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
                self._check_ollama()
                self._check_arkhan()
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
            # Backoff: esperar 2 min después del 3er fallo
            cooldown = 120 if self._retries["ollama"] > MAX_RETRIES else 0
            if now - self._last_restart["ollama"] > cooldown:
                if restart_ollama():
                    self._total_restarts["ollama"] += 1
                    self._last_restart["ollama"] = now
                    self.state["ollama_healthy"] = True
                else:
                    self.state["ollama_healthy"] = False
        save_state(self.state)

    def _check_arkhan(self):
        # Verificar PID guardado
        pid = self.state.get("arkhan_pid")
        pid_alive = is_pid_alive(pid) if pid else False

        # Verificar que el dashboard responde
        dash_alive = check_dashboard()

        if pid_alive and dash_alive:
            self._retries["arkhan"] = 0
            self.state["arkhan_healthy"] = True
            return

        # Si el PID vive pero el dashboard no responde — posiblemente colgado
        if pid_alive and not dash_alive:
            log("ARKHAN corre pero el dashboard no responde — puede estar colgado", "WARN")
            self._retries["arkhan"] += 1
            if self._retries["arkhan"] >= 2:
                log("Forzando reinicio de ARKHAN por dashboard colgado", "HEAL")
                try:
                    psutil.Process(pid).terminate()
                except Exception:
                    pass
                time.sleep(3)
                if restart_arkhan(self.state):
                    self._total_restarts["arkhan"] += 1
        elif not pid_alive:
            log("ARKHAN no está corriendo", "WARN")
            self._retries["arkhan"] += 1
            now = time.time()
            cooldown = 120 if self._retries["arkhan"] > MAX_RETRIES else 10
            if now - self._last_restart["arkhan"] > cooldown:
                if restart_arkhan(self.state):
                    self._total_restarts["arkhan"] += 1
                    self._last_restart["arkhan"] = now

        save_state(self.state)

    def _print_report(self):
        log("-" * 40)
        log(f"  Reinicios totales — Ollama: {self._total_restarts['ollama']}  ARKHAN: {self._total_restarts['arkhan']}")
        log(f"  Ollama: {'✓' if check_ollama() else '✗'}  Dashboard: {'✓' if check_dashboard() else '✗'}")
        log("-" * 40)


if __name__ == "__main__":
    guardian = ArkhanGuardian()
    guardian.start()
