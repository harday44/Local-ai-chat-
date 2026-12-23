import http.server
import json
import os
import socketserver
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid

APP_DIR = os.path.dirname(os.path.abspath(__file__))
PUBLIC_DIR = os.path.join(APP_DIR, "public")
DATA_DIR = os.path.join(APP_DIR, "data")
CHATS_FILE = os.path.join(DATA_DIR, "chats.json")
CONFIG_FILE = os.path.join(DATA_DIR, "config.json")

PORT = 3848
NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

DEFAULT_CONFIG = {
    "provider": "ollama",
    "base_url": "http://127.0.0.1:11434",
    "api_key": "",
    "model": "llama3.2:3b",
    "system_prompt": "You are a helpful, concise, and accurate local AI assistant.",
    "temperature": 0.7,
    "theme": "dark",
    "font_size": "normal",
}

PROVIDER_DEFAULTS = {
    "ollama": "http://127.0.0.1:11434",
    "lmstudio": "http://127.0.0.1:1234/v1",
    "llamacpp": "http://127.0.0.1:8080/v1",
    "custom": "http://127.0.0.1:8000/v1",
}


def ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(CHATS_FILE):
        with open(CHATS_FILE, "w", encoding="utf-8") as f:
            json.dump({"chats": []}, f, indent=2)
    if not os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_CONFIG, f, indent=2)


def load_config():
    ensure_data_dir()
    cfg = dict(DEFAULT_CONFIG)
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            cfg.update(data)
    except Exception:
        pass
    return cfg


def save_config(new_cfg):
    cfg = load_config()
    cfg.update(new_cfg)
    ensure_data_dir()
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
    return cfg


def load_chats():
    ensure_data_dir()
    try:
        with open(CHATS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict) and isinstance(data.get("chats"), list):
                return data["chats"]
    except Exception:
        pass
    return []


def save_chats(chats):
    ensure_data_dir()
    with open(CHATS_FILE, "w", encoding="utf-8") as f:
        json.dump({"chats": chats}, f, indent=2, ensure_ascii=False)


def normalize_base_url(url, provider):
    u = (url or "").strip().rstrip("/")
    if not u:
        return PROVIDER_DEFAULTS.get(provider, "http://127.0.0.1:11434")
    return u


def is_ollama_running(base_url="http://127.0.0.1:11434"):
    try:
        req = urllib.request.Request(f"{base_url}/api/tags", method="GET")
        with NO_PROXY_OPENER.open(req, timeout=1.5) as resp:
            return resp.status == 200
    except Exception:
        return False


def start_ollama_if_needed(base_url="http://127.0.0.1:11434"):
    if is_ollama_running(base_url):
        return True
    if "127.0.0.1:11434" not in base_url and "localhost:11434" not in base_url:
        return False
    creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    try:
        subprocess.Popen(
            ["ollama", "serve"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creationflags,
        )
    except FileNotFoundError:
        return False

    for _ in range(30):
        if is_ollama_running(base_url):
            return True
        time.sleep(0.3)
    return False


def prewarm_default_model():
    cfg = load_config()
    if cfg.get("provider") != "ollama":
        return
    base_url = normalize_base_url(cfg.get("base_url"), "ollama")
    if not start_ollama_if_needed(base_url):
        return
    try:
        payload = json.dumps({
            "model": cfg.get("model") or "llama3.2:3b",
            "messages": [],
            "keep_alive": "10m",
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{base_url}/api/chat",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with NO_PROXY_OPENER.open(req, timeout=300):
            pass
    except Exception:
        pass


def fetch_models(cfg):
    provider = cfg.get("provider", "ollama")
    base_url = normalize_base_url(cfg.get("base_url"), provider)
    api_key = (cfg.get("api_key") or "").strip()
    headers = {}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    if provider == "ollama":
        if not start_ollama_if_needed(base_url):
            return False, [], "Ollama is not running and could not be started."
        req = urllib.request.Request(f"{base_url}/api/tags", headers=headers, method="GET")
        with NO_PROXY_OPENER.open(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        models = [m.get("name") for m in data.get("models", []) if m.get("name")]
        return True, models, None

    models_url = f"{base_url}/models" if base_url.endswith("/v1") else f"{base_url}/v1/models"
    req = urllib.request.Request(models_url, headers=headers, method="GET")
    with NO_PROXY_OPENER.open(req, timeout=5) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    models = [m.get("id") for m in data.get("data", []) if m.get("id")]
    return True, models, None


def stop_ollama_process():
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    if sys.platform == "win32":
        subprocess.Popen(
            ["taskkill", "/F", "/IM", "ollama.exe"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
        )
    else:
        subprocess.Popen(
            ["pkill", "-f", "ollama serve"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


class ChatHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format, *args):
        pass

    def _send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def _write_chunk(self, data_bytes):
        chunk_header = f"{len(data_bytes):X}\r\n".encode("ascii")
        self.wfile.write(chunk_header)
        self.wfile.write(data_bytes)
        self.wfile.write(b"\r\n")
        self.wfile.flush()

    def do_GET(self):
        path = self.path.split("?", 1)[0]

        if path == "/" or path == "/index.html":
            index_path = os.path.join(PUBLIC_DIR, "index.html")
            try:
                with open(index_path, "rb") as f:
                    content = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)
            except FileNotFoundError:
                self._send_json(404, {"error": "index.html not found"})
            return

        if path == "/api/health":
            cfg = load_config()
            provider = cfg.get("provider", "ollama")
            base_url = normalize_base_url(cfg.get("base_url"), provider)
            online = False
            try:
                online, _, _ = fetch_models(cfg) if provider != "ollama" else (is_ollama_running(base_url), [], None)
            except Exception:
                online = False
            self._send_json(200, {
                "ok": True,
                "backend_online": online,
                "provider": provider,
                "default_model": cfg.get("model"),
                "os": sys.platform,
            })
            return

        if path == "/api/config":
            self._send_json(200, {"config": load_config(), "provider_defaults": PROVIDER_DEFAULTS})
            return

        if path == "/api/models":
            cfg = load_config()
            try:
                ok, models, err = fetch_models(cfg)
                if not ok:
                    self._send_json(503, {"error": err or "Backend unavailable."})
                    return
                self._send_json(200, {"models": models, "default": cfg.get("model")})
            except Exception as exc:
                self._send_json(502, {"error": str(exc)})
            return

        if path == "/api/chats":
            self._send_json(200, {"chats": load_chats()})
            return

        self._send_json(404, {"error": "Not found"})

    def do_POST(self):
        path = self.path.split("?", 1)[0]

        if path == "/api/config":
            body = self._read_json()
            cfg = save_config(body)
            self._send_json(200, {"config": cfg})
            return

        if path == "/api/chats":
            body = self._read_json()
            chats = load_chats()
            chat = {
                "id": body.get("id") or str(uuid.uuid4()),
                "title": body.get("title") or "New Chat",
                "model": body.get("model") or load_config().get("model"),
                "updatedAt": int(time.time() * 1000),
                "messages": body.get("messages") or [],
            }
            existing_idx = next((i for i, c in enumerate(chats) if c["id"] == chat["id"]), None)
            if existing_idx is not None:
                chats[existing_idx] = chat
            else:
                chats.insert(0, chat)
            chats.sort(key=lambda c: c.get("updatedAt", 0), reverse=True)
            save_chats(chats)
            self._send_json(200, {"chat": chat})
            return

        if path == "/api/chat":
            cfg = load_config()
            provider = cfg.get("provider", "ollama")
            base_url = normalize_base_url(cfg.get("base_url"), provider)
            api_key = (cfg.get("api_key") or "").strip()

            body = self._read_json()
            model = body.get("model") or cfg.get("model") or "llama3.2:3b"
            messages = body.get("messages") or []
            system_prompt = (body.get("system_prompt") if body.get("system_prompt") is not None else cfg.get("system_prompt", "")).strip()
            temperature = float(body.get("temperature") if body.get("temperature") is not None else cfg.get("temperature", 0.7))

            full_messages = []
            if system_prompt:
                full_messages.append({"role": "system", "content": system_prompt})
            full_messages.extend(messages)

            if provider == "ollama":
                if not start_ollama_if_needed(base_url):
                    self._send_json(503, {"error": "Could not connect to Ollama. Make sure Ollama is installed."})
                    return
                endpoint = f"{base_url}/api/chat"
                payload = json.dumps({
                    "model": model,
                    "messages": full_messages,
                    "stream": True,
                    "options": {"temperature": temperature},
                }).encode("utf-8")
            else:
                endpoint = f"{base_url}/chat/completions" if base_url.endswith("/v1") else f"{base_url}/v1/chat/completions"
                payload = json.dumps({
                    "model": model,
                    "messages": full_messages,
                    "stream": True,
                    "temperature": temperature,
                }).encode("utf-8")

            headers = {"Content-Type": "application/json"}
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"

            req = urllib.request.Request(endpoint, data=payload, headers=headers, method="POST")
            headers_sent = False
            try:
                with NO_PROXY_OPENER.open(req, timeout=300) as resp:
                    self.send_response(200)
                    self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
                    self.send_header("Cache-Control", "no-cache")
                    self.send_header("Transfer-Encoding", "chunked")
                    self.end_headers()
                    headers_sent = True

                    while True:
                        line = resp.readline()
                        if not line:
                            break
                        if provider == "ollama":
                            self._write_chunk(line)
                        else:
                            text_line = line.decode("utf-8", errors="replace").strip()
                            if not text_line or not text_line.startswith("data:"):
                                continue
                            data_part = text_line[5:].strip()
                            if data_part == "[DONE]":
                                break
                            try:
                                parsed = json.loads(data_part)
                                delta = parsed.get("choices", [{}])[0].get("delta", {}).get("content", "")
                                if delta:
                                    ndjson = json.dumps({"message": {"role": "assistant", "content": delta}}).encode("utf-8") + b"\n"
                                    self._write_chunk(ndjson)
                            except Exception:
                                pass

                    self.wfile.write(b"0\r\n\r\n")
                    self.wfile.flush()
            except urllib.error.HTTPError as exc:
                err_body = exc.read().decode("utf-8", errors="replace")
                if not headers_sent:
                    self._send_json(exc.code, {"error": err_body})
            except Exception as exc:
                if not headers_sent:
                    try:
                        self._send_json(502, {"error": str(exc)})
                    except Exception:
                        pass
            return

        if path == "/api/shutdown":
            body = self._read_json()
            if body.get("stopOllama"):
                stop_ollama_process()
            self._send_json(200, {"ok": True})
            os._exit(0)
            return

        self._send_json(404, {"error": "Not found"})

    def do_DELETE(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/chats":
            save_chats([])
            self._send_json(200, {"ok": True})
            return
        if path.startswith("/api/chats/"):
            chat_id = path[len("/api/chats/"):]
            chats = [c for c in load_chats() if c.get("id") != chat_id]
            save_chats(chats)
            self._send_json(200, {"ok": True})
            return
        self._send_json(404, {"error": "Not found"})


class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    ensure_data_dir()
    threading.Thread(target=prewarm_default_model, daemon=True).start()
    server = ThreadingHTTPServer(("127.0.0.1", PORT), ChatHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
