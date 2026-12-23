import ctypes
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser

APP_DIR = os.path.dirname(os.path.abspath(__file__))
SERVER_SCRIPT = os.path.join(APP_DIR, "server.py")
CONFIG_FILE = os.path.join(APP_DIR, "data", "config.json")
ICON_ICO = os.path.join(APP_DIR, "icon.ico")
ICON_PNG = os.path.join(APP_DIR, "icon.png")
WEBVIEW_DATA = os.path.join(APP_DIR, "webview_data")
PORT = 3848
APP_URL = f"http://127.0.0.1:{PORT}"
NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def get_provider():
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f).get("provider", "ollama")
    except Exception:
        return "ollama"


def is_server_running():
    try:
        with NO_PROXY_OPENER.open(f"{APP_URL}/api/health", timeout=0.8) as resp:
            return resp.status == 200
    except Exception:
        return False


def is_ollama_running():
    try:
        with NO_PROXY_OPENER.open("http://127.0.0.1:11434/api/tags", timeout=0.8) as resp:
            return resp.status == 200
    except Exception:
        return False


def get_background_python():
    if sys.platform == "win32":
        pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        if os.path.exists(pythonw):
            return pythonw
    return sys.executable


def start_background_services():
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0

    if get_provider() == "ollama" and not is_ollama_running():
        try:
            subprocess.Popen(
                ["ollama", "serve"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=flags,
            )
        except FileNotFoundError:
            pass

    if not is_server_running():
        subprocess.Popen(
            [get_background_python(), SERVER_SCRIPT],
            cwd=APP_DIR,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
        )
        for _ in range(30):
            if is_server_running():
                break
            time.sleep(0.15)


def open_fallback_browser():
    profile_dir = os.path.join(APP_DIR, "browser_profile")
    os.makedirs(profile_dir, exist_ok=True)
    candidates = []
    if sys.platform == "win32":
        candidates = [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        ]
    elif sys.platform == "darwin":
        candidates = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        ]
    else:
        for cmd in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge"):
            found = shutil.which(cmd)
            if found:
                candidates.append(found)

    for exe in candidates:
        if os.path.exists(exe):
            subprocess.Popen([
                exe,
                f"--app={APP_URL}",
                f"--user-data-dir={profile_dir}",
                "--window-size=1100,780",
            ])
            return
    webbrowser.open(APP_URL)


def main():
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("LocalAIChat.App.1")
        except Exception:
            pass

    os.makedirs(WEBVIEW_DATA, exist_ok=True)
    start_background_services()

    try:
        import webview

        icon = ICON_ICO if sys.platform == "win32" else ICON_PNG
        webview.create_window(
            "Local AI Chat",
            APP_URL,
            width=1100,
            height=780,
            min_size=(540, 480),
            background_color="#212121",
        )
        webview.start(
            icon=icon if os.path.exists(icon) else None,
            storage_path=WEBVIEW_DATA,
            private_mode=False,
        )
    except Exception:
        open_fallback_browser()


if __name__ == "__main__":
    main()
