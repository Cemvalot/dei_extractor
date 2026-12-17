"""Run the API and exported frontend inside a desktop window."""

import sys
import threading
import time
from pathlib import Path


def frontend_directory() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
    return base / "frontend" / "out"


def start_server():
    import uvicorn

    from webapp.server.main import app, mount_frontend

    mount_frontend(frontend_directory())
    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, name="edte-server", daemon=True)
    thread.start()

    deadline = time.monotonic() + 30
    while not server.started:
        if not thread.is_alive():
            raise RuntimeError("The local server stopped during startup")
        if time.monotonic() >= deadline:
            server.should_exit = True
            thread.join(timeout=5)
            raise TimeoutError("The local server did not start in 30 seconds")
        time.sleep(0.05)

    sockets = [sock for listener in server.servers for sock in listener.sockets]
    if not sockets:
        server.should_exit = True
        thread.join(timeout=5)
        raise RuntimeError("The local server has no listening socket")
    port = sockets[0].getsockname()[1]
    return server, thread, f"http://127.0.0.1:{port}/"


def run() -> None:
    import webview

    # pywebview disables browser downloads by default. The UI creates a ZIP
    # blob and starts a download from an anchor, so explicitly allow it.
    webview.settings["ALLOW_DOWNLOADS"] = True

    server, thread, url = start_server()
    try:
        webview.create_window("EDTE", url, width=1200, height=800, min_size=(800, 600))
        webview.start()
    finally:
        server.should_exit = True
        thread.join(timeout=15)


def show_error(message: str) -> None:
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, message, "EDTE startup error", 0x10)
    else:
        print(message, file=sys.stderr)


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:
        show_error(f"Could not start EDTE:\n{exc}")
        raise SystemExit(1)
