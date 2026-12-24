"""Serve API and built web app together. Hosted preview can use an additional port."""

import os, sys, asyncio
from pathlib import Path

root = Path(__file__).resolve().parent
os.chdir(root)
if Path("data/smol/config.json").exists():
    os.environ.setdefault("LOCAL_MODEL", str(root / "data/smol"))
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import uvicorn
from fastapi.staticfiles import StaticFiles
from desk import app

app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="ui")
if __name__ == "__main__":
    import socket

    sockets = []
    for port in [8002, 5173] + ([3000] if "--preview" in sys.argv else []):
        sock = socket.socket()
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(
            (
                "0.0.0.0" if port == 3000 or "--container" in sys.argv else "127.0.0.1",
                port,
            )
        )
        sock.listen(128)
        sockets.append(sock)
    uvicorn.Server(uvicorn.Config(app, log_level="info")).run(sockets=sockets)
