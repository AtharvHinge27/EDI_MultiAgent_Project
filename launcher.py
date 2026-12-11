import os
import sys
import time
import socket
import shutil
import subprocess
import webbrowser
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FRONTEND_DIR = ROOT / "frontend"
BACKEND_PORT = 8000
FRONTEND_PORT = 5173
BACKEND_URL = f"http://127.0.0.1:{BACKEND_PORT}/api/health"
FRONTEND_URL = f"http://localhost:{FRONTEND_PORT}"


def is_port_open(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


def wait_for_http(url: str, timeout: int = 25) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            pass
        time.sleep(0.5)
    return False


def stop_services():
    print("=" * 70)
    print("  EDI Multi-Agent Verification Architecture - Stopping Services")
    print("=" * 70)
    stopped = False
    for port in (BACKEND_PORT, FRONTEND_PORT):
        try:
            out = subprocess.check_output(
                ["netstat", "-ano", "-p", "TCP"], text=True, errors="ignore"
            )
            pids = set()
            for line in out.splitlines():
                parts = line.split()
                if len(parts) >= 5 and parts[3] == "LISTENING" and parts[1].endswith(f":{port}"):
                    if parts[4].isdigit() and parts[4] != "0":
                        pids.add(parts[4])
            for pid in pids:
                print(f"[STOP] Stopping PID {pid} on port {port}...")
                subprocess.run(["taskkill", "/F", "/T", "/PID", pid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                stopped = True
        except Exception as e:
            print(f"[WARN] Could not inspect port {port}: {e}")
    if not stopped:
        print("[INFO] No running services found on ports 8000 or 5173.")
    else:
        print("[OK] Services stopped.")


def main():
    if "--stop" in sys.argv:
        stop_services()
        return

    print("=" * 70)
    print("  EDI Multi-Agent Verification Architecture - One-Click Launcher")
    print("=" * 70)
    print()

    # 1. Check Python version
    print(f"[OK] Python {sys.version.split()[0]} ({sys.executable})")

    # 2. Check Node.js and npm
    node_path = shutil.which("node")
    npm_path = shutil.which("npm.cmd") or shutil.which("npm")
    if not node_path or not npm_path:
        print("[ERROR] Node.js / npm is not installed or not in PATH.")
        print("        Please install Node.js 18+ and run START_PROJECT.bat again.")
        sys.exit(1)
    print(f"[OK] Node.js found: {node_path}")

    # 3. Check backend dependencies
    try:
        import fastapi, uvicorn, pydantic, httpx, dotenv, PIL  # noqa: F401
        from google import genai  # noqa: F401
        print("[OK] Backend Python dependencies verified.")
    except ImportError as e:
        print(f"[ERROR] Missing backend dependency: {e}")
        print("        Run: pip install -r backend\\requirements.txt")
        sys.exit(1)

    # 4. Check frontend dependencies
    if not (FRONTEND_DIR / "node_modules").exists():
        print("[ERROR] Frontend dependencies missing (frontend\\node_modules not found).")
        print("        Run: cd frontend && npm install")
        sys.exit(1)
    print("[OK] Frontend Node dependencies verified.")

    # 5. Check backend/.env (preserve existing file)
    if (ROOT / "backend" / ".env").exists():
        print("[OK] Using existing backend\\.env configuration.")
    else:
        print("[WARN] backend\\.env not found. Running in Local Deterministic Fallback mode.")
    print()

    new_console = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)

    # 6. Start backend if not already listening
    if is_port_open(BACKEND_PORT):
        print(f"[INFO] Backend already listening on port {BACKEND_PORT}.")
    else:
        print(f"[START] Starting FastAPI backend on http://127.0.0.1:{BACKEND_PORT} ...")
        subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "backend.main:app", "--reload", "--host", "127.0.0.1", "--port", str(BACKEND_PORT)],
            cwd=str(ROOT),
            creationflags=new_console,
        )

    # 7. Start frontend if not already listening
    if is_port_open(FRONTEND_PORT):
        print(f"[INFO] Frontend already listening on port {FRONTEND_PORT}.")
    else:
        print(f"[START] Starting React/Vite frontend on {FRONTEND_URL} ...")
        subprocess.Popen(
            [npm_path, "run", "dev", "--", "--port", str(FRONTEND_PORT)],
            cwd=str(FRONTEND_DIR),
            creationflags=new_console,
        )

    # 8. Wait for real HTTP 200 from both services
    print("\n[WAIT] Waiting for backend and frontend to become ready...")
    backend_ok = wait_for_http(BACKEND_URL, timeout=25)
    frontend_ok = wait_for_http(FRONTEND_URL, timeout=25)

    if backend_ok:
        print(f"[OK] Backend ready at {BACKEND_URL}")
    else:
        print(f"[WARN] Backend did not respond at {BACKEND_URL}. Check the backend console window.")

    if frontend_ok:
        print(f"[OK] Frontend ready! Opening {FRONTEND_URL} in your browser...")
        webbrowser.open(FRONTEND_URL)
    else:
        print(f"[ERROR] Frontend did not respond at {FRONTEND_URL}. Check the frontend console window.")
        sys.exit(1)

    print()
    print("=" * 70)
    print("  Project is running!")
    print(f"  - Frontend : {FRONTEND_URL}")
    print(f"  - Backend  : http://127.0.0.1:{BACKEND_PORT} (Docs: http://127.0.0.1:{BACKEND_PORT}/docs)")
    print("  To stop both services, double-click STOP_PROJECT.bat")
    print("=" * 70)


if __name__ == "__main__":
    main()
