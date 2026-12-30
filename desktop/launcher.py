"""Inicia o servidor local e abre a janela do aplicativo.

    python -m desktop.launcher            janela própria (WebView2 no Windows)
    python -m desktop.launcher --browser  abre no navegador padrão
    python -m desktop.launcher --server   só a API, na porta 8756 (desenvolvimento)
"""

from __future__ import annotations

import argparse
import logging
import socket
import sys
import threading
import time
import webbrowser
from logging.handlers import RotatingFileHandler
from pathlib import Path

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import uvicorn  # noqa: E402

from nexus.config import load_paths  # noqa: E402
from nexus.main import create_app  # noqa: E402

DEV_PORT = 8756
log = logging.getLogger("nexus")


def configure_logging() -> Path:
    path = load_paths().ensure().data / "nexus.log"
    handler = RotatingFileHandler(path, maxBytes=1_000_000, backupCount=1, encoding="utf-8")
    logging.basicConfig(
        level=logging.INFO,
        handlers=[handler],
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    return path


def show_error(message: str) -> None:
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, message, "NEXUS R6", 0x10)
    elif sys.stderr:
        print(message, file=sys.stderr)


class LocalServer:
    """Uvicorn em uma thread, em uma porta livre escolhida pelo sistema."""

    def __init__(self) -> None:
        self._socket = socket.socket()
        self._socket.bind(("127.0.0.1", 0))
        self.url = f"http://127.0.0.1:{self._socket.getsockname()[1]}"
        # log_config=None: sem console, a configuração padrão do uvicorn falha.
        config = uvicorn.Config(create_app(), log_config=None, access_log=False)
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(
            target=self._server.run, kwargs={"sockets": [self._socket]}, daemon=True
        )

    def start(self) -> None:
        self._thread.start()
        deadline = time.monotonic() + 20
        while not self._server.started:
            if not self._thread.is_alive() or time.monotonic() > deadline:
                raise RuntimeError("O servidor local não iniciou.")
            time.sleep(0.05)

    def wait(self) -> None:
        while self._thread.is_alive():
            self._thread.join(0.5)

    def stop(self) -> None:
        self._server.should_exit = True
        self._thread.join(5)


def open_window(url: str) -> bool:
    """Devolve False se não houver como criar uma janela neste sistema."""
    try:
        import webview

        webview.create_window(
            "NEXUS R6", url, width=1360, height=860, min_size=(900, 620),
            background_color="#16191d", text_select=True,
        )
        webview.start()
        return True
    except Exception:
        log.exception("Janela própria indisponível; usando o navegador.")
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="NEXUS R6")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--browser", action="store_true", help="abrir no navegador padrão")
    mode.add_argument("--server", action="store_true", help=f"só a API, na porta {DEV_PORT}")
    args = parser.parse_args()

    if args.server:
        uvicorn.run(create_app(), host="127.0.0.1", port=DEV_PORT)
        return 0

    log_path = None
    try:
        log_path = configure_logging()
        server = LocalServer()
        server.start()
    except Exception as exc:
        log.exception("Falha ao iniciar")
        show_error(f"O NEXUS R6 não conseguiu iniciar.\n\n{exc}\n\nDetalhes: {log_path or '-'}")
        return 1

    if args.browser or not open_window(server.url):
        webbrowser.open(server.url)
        if sys.stdout:
            print(f"NEXUS R6 em {server.url}. Pressione Ctrl+C para encerrar.", flush=True)
        try:
            server.wait()
        except KeyboardInterrupt:
            pass
    else:
        # Dá tempo de o último salvamento automático chegar ao servidor.
        time.sleep(0.5)
    server.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
