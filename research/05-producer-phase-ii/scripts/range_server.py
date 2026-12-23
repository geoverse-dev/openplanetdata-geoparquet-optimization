"""Instrumented local HTTP Range server used by the Phase II benchmark."""

from __future__ import annotations

import http.server
import re
import socket
import threading
import time
from pathlib import Path


class RangeServer(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, root: Path):
        self.root = root.resolve()
        self.delay_seconds = 0.0
        self.bytes_per_second = 0.0
        self.next_send = 0.0
        self.rate_lock = threading.Lock()
        self.events: list[dict[str, object]] = []
        self.events_lock = threading.Lock()
        super().__init__(("127.0.0.1", 0), RangeHandler)

    def mark(self) -> int:
        with self.events_lock:
            return len(self.events)

    def since(self, mark: int) -> list[dict[str, object]]:
        with self.events_lock:
            return list(self.events[mark:])


class RangeHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def setup(self) -> None:
        super().setup()
        self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

    def log_message(self, *_args: object) -> None:
        pass

    def do_HEAD(self) -> None:
        self._serve(send_body=False)

    def do_GET(self) -> None:
        self._serve(send_body=True)

    def _serve(self, send_body: bool) -> None:
        started = time.perf_counter()
        sent = 0
        name = self.path.lstrip("/")
        path = self.server.root / name
        if "/" in name or not name.endswith(".parquet") or not path.is_file():
            self.send_error(404)
            return
        size = path.stat().st_size
        low, high, status = 0, size - 1, 200
        range_header = self.headers.get("Range", "")
        if range_header:
            match = re.fullmatch(r"bytes=(\d*)-(\d*)", range_header)
            if not match or not any(match.groups()):
                self.send_error(416)
                return
            first, last = match.groups()
            low = int(first) if first else max(0, size - int(last))
            high = min(size - 1, int(last)) if first and last else size - 1
            if low > high:
                self.send_error(416)
                return
            status = 206
        time.sleep(self.server.delay_seconds)
        self.send_response(status)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Type", "application/vnd.apache.parquet")
        self.send_header("Content-Length", str(high - low + 1))
        if status == 206:
            self.send_header("Content-Range", f"bytes {low}-{high}/{size}")
        self.end_headers()
        try:
            if send_body:
                with path.open("rb") as stream:
                    stream.seek(low)
                    remaining = high - low + 1
                    while remaining:
                        data = stream.read(min(remaining, 64 * 1024))
                        if not data:
                            break
                        if self.server.bytes_per_second:
                            with self.server.rate_lock:
                                now = time.monotonic()
                                finish = max(now, self.server.next_send) + len(data) / self.server.bytes_per_second
                                self.server.next_send = finish
                            time.sleep(max(0.0, finish - time.monotonic()))
                        self.wfile.write(data)
                        sent += len(data)
                        remaining -= len(data)
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            event = {"method": self.command, "file": name, "range": range_header,
                     "status": status, "offset": low, "bytes": sent,
                     "seconds": time.perf_counter() - started}
            with self.server.events_lock:
                self.server.events.append(event)

