import subprocess
import requests
import time
import os
import threading

class ArkhanKernel:
    def __init__(self):
        self.core_path = "D:\\ARKHAN_CORE"
        self.model_path = os.path.join(self.core_path, "arkhan_kernel.gguf")
        self.server_process = None
        
    def start_server(self):
        cmd = [
            os.path.join(self.core_path, "llama-server.exe"),
            "-m", self.model_path,
            "--port", "7777",
            "-c", "8192",
            "--batch-size", "512",
            "--ubatch-size", "512",
            "--ctx-size", "8192",
            "--n-gpu-layers", "0",
            "--threads", "4",
            "--low-vram"
        ]
        self.server_process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        time.sleep(5)
        
    def query(self, prompt):
        url = "http://localhost:7777/completion"
        payload = {
            "prompt": f"<|im_start|>system\nEres Arkhan V3, un kernel de IA soberano.<|im_end|>\n<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n",
            "n_predict": 500
        }
        try:
            response = requests.post(url, json=payload)
            return response.json()["content"]
        except Exception as e:
            return f"Error: {e}"
    
    def run(self):
        print("="*60)
        print("    ARKHAN V3 KERNEL - GOD MODE ACTIVADO")
        print("="*60)
        self.start_server()
        print("\n✅ Arkhan V3 está despierto y listo.")
        print("📍 API: http://localhost:7777\n")
        while True:
            user_input = input("Arkhan> ")
            if user_input.lower() in ['salir', 'exit', 'quit']: break
            print(f"\n{self.query(user_input)}\n")
        if self.server_process: self.server_process.terminate()

if __name__ == "__main__":
    ArkhanKernel().run()
