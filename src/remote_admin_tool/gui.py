from __future__ import annotations

import asyncio
import base64
import traceback
import json
from pathlib import Path
import threading
from dataclasses import dataclass
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from .server import RemoteAdminServer


@dataclass(slots=True)
class ClientRow:
    client_id: str
    hostname: str


class ServerRuntime:
    def __init__(self, host: str, port: int, token: str) -> None:
        self.host = host
        self.port = port
        self.token = token
        self._thread: threading.Thread | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._server: RemoteAdminServer | None = None
        self._ready = threading.Event()
        self._error: BaseException | None = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        if self.running:
            return
        self._ready.clear()
        self._error = None
        self._thread = threading.Thread(target=self._thread_main, daemon=True)
        self._thread.start()
        if not self._ready.wait(timeout=5):
            raise TimeoutError("Server did not start in time")
        if self._error is not None:
            raise self._error

    def stop(self) -> None:
        if self._loop is None or self._server is None:
            return
        future = asyncio.run_coroutine_threadsafe(self._server.close(), self._loop)
        future.result(timeout=5)
        if self._thread is not None:
            self._thread.join(timeout=5)

    def client_summaries(self) -> list[ClientRow]:
        if self._server is None:
            return []
        return [ClientRow(**item) for item in self._server.client_summaries()]

    def request(self, client_id: str, action: str, payload: dict[str, object]) -> dict[str, object]:
        if self._loop is None or self._server is None:
            raise RuntimeError("Server is not running")
        future = asyncio.run_coroutine_threadsafe(self._server.request(client_id, action, payload), self._loop)
        return future.result(timeout=30)

    def _thread_main(self) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self._loop = loop
        server = RemoteAdminServer(host=self.host, port=self.port, token=self.token)
        self._server = server
        try:
            loop.run_until_complete(server.start())
            self._ready.set()
            try:
                loop.run_until_complete(server.serve_forever())
            except asyncio.CancelledError:
                pass
        except BaseException as exc:
            self._error = exc
            self._ready.set()
        finally:
            if self._server is not None:
                loop.run_until_complete(self._server.close())
            loop.close()


class RemoteAdminGui:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("Remote Admin Tool")
        self.root.geometry("980x640")

        self.server = ServerRuntime(host="127.0.0.1", port=8765, token="change-me")
        self.client_rows: list[ClientRow] = []
        self.selected_client_id: str | None = None

        self.host_var = tk.StringVar(value="127.0.0.1")
        self.port_var = tk.StringVar(value="8765")
        self.token_var = tk.StringVar(value="change-me")
        self.status_var = tk.StringVar(value="Stopped")

        self._build_ui()
        self._refresh_clients_periodically()

    def _build_ui(self) -> None:
        top = ttk.Frame(self.root, padding=10)
        top.pack(fill=tk.X)

        ttk.Label(top, text="Host").grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(top, textvariable=self.host_var, width=16).grid(row=0, column=1, padx=(6, 16))
        ttk.Label(top, text="Port").grid(row=0, column=2, sticky=tk.W)
        ttk.Entry(top, textvariable=self.port_var, width=8).grid(row=0, column=3, padx=(6, 16))
        ttk.Label(top, text="Token").grid(row=0, column=4, sticky=tk.W)
        ttk.Entry(top, textvariable=self.token_var, width=18, show="*").grid(row=0, column=5, padx=(6, 16))

        ttk.Button(top, text="Start Server", command=self.start_server).grid(row=0, column=6, padx=4)
        ttk.Button(top, text="Stop Server", command=self.stop_server).grid(row=0, column=7, padx=4)
        ttk.Label(top, textvariable=self.status_var).grid(row=0, column=8, padx=(16, 0))

        main = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        left = ttk.Frame(main, padding=10)
        right = ttk.Frame(main, padding=10)
        main.add(left, weight=1)
        main.add(right, weight=3)

        ttk.Label(left, text="Connected Clients").pack(anchor=tk.W)
        self.client_list = tk.Listbox(left, height=18)
        self.client_list.pack(fill=tk.BOTH, expand=True, pady=(6, 6))
        self.client_list.bind("<<ListboxSelect>>", self._on_client_selected)
        ttk.Button(left, text="Refresh", command=self.refresh_clients).pack(fill=tk.X)

        action_bar = ttk.Frame(right)
        action_bar.pack(fill=tk.X)
        ttk.Button(action_bar, text="System Info", command=self.show_system_info).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(action_bar, text="List Files", command=self.list_files).pack(side=tk.LEFT, padx=6)
        ttk.Button(action_bar, text="Read File", command=self.read_file).pack(side=tk.LEFT, padx=6)
        ttk.Button(action_bar, text="Run File", command=self.run_file).pack(side=tk.LEFT, padx=6)
        ttk.Button(action_bar, text="Clear Output", command=self.clear_output).pack(side=tk.RIGHT)

        self.output = tk.Text(right, wrap=tk.NONE)
        self.output.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

    def start_server(self) -> None:
        try:
            if self.server.running:
                self.server.stop()
            self.server = ServerRuntime(
                host=self.host_var.get().strip(),
                port=int(self.port_var.get().strip()),
                token=self.token_var.get().strip(),
            )
            self.server.start()
        except Exception as exc:
            messagebox.showerror("Start Server", str(exc))
            self.status_var.set("Stopped")
            return

        self.status_var.set(f"Running on {self.host_var.get()}:{self.port_var.get()}")
        self.write_output("Server started.\n")
        self.refresh_clients()

    def stop_server(self) -> None:
        try:
            if self.server.running:
                self.server.stop()
        except Exception as exc:
            messagebox.showerror("Stop Server", str(exc))
            return
        self.status_var.set("Stopped")
        self.write_output("Server stopped.\n")
        self.refresh_clients()

    def refresh_clients(self) -> None:
        self.client_rows = self.server.client_summaries()
        self.client_list.delete(0, tk.END)
        for row in self.client_rows:
            self.client_list.insert(tk.END, f"{row.client_id}  |  {row.hostname}")
        if not self.client_rows:
            self.selected_client_id = None

    def selected_client(self) -> ClientRow | None:
        selection = self.client_list.curselection()
        if not selection:
            return None
        index = selection[0]
        if index >= len(self.client_rows):
            return None
        return self.client_rows[index]

    def _on_client_selected(self, _event: object) -> None:
        row = self.selected_client()
        self.selected_client_id = row.client_id if row else None

    def require_client(self) -> str | None:
        row = self.selected_client()
        if row is None:
            messagebox.showinfo("Client", "Select a client first.")
            return None
        return row.client_id

    def show_system_info(self) -> None:
        client_id = self.require_client()
        if client_id is None:
            return
        try:
            result = self.server.request(client_id, "system_info", {})
            self.write_output(json.dumps(result["result"], indent=2, ensure_ascii=False) + "\n")
        except Exception as exc:
            messagebox.showerror("System Info", str(exc))

    def list_files(self) -> None:
        client_id = self.require_client()
        if client_id is None:
            return
        path = simpledialog.askstring("List Files", "Path inside client root:", initialvalue=".")
        if path is None:
            return
        try:
            result = self.server.request(client_id, "list_dir", {"path": path})
            lines = []
            for entry in result["result"]["entries"]:
                suffix = "/" if entry["is_dir"] else ""
                lines.append(f"{entry['name']}{suffix}  ({entry['size']} bytes)")
            self.write_output("\n".join(lines) + "\n")
        except Exception as exc:
            messagebox.showerror("List Files", str(exc))

    def read_file(self) -> None:
        client_id = self.require_client()
        if client_id is None:
            return
        path = simpledialog.askstring("Read File", "File path inside client root:")
        if path is None:
            return
        try:
            result = self.server.request(client_id, "read_file", {"path": path})
            content = base64.b64decode(result["result"]["content"])
            try:
                text = content.decode("utf-8")
            except UnicodeDecodeError:
                text = result["result"]["content"]
            self.write_output(text + "\n")
        except Exception as exc:
            messagebox.showerror("Read File", str(exc))

    def run_file(self) -> None:
        client_id = self.require_client()
        if client_id is None:
            return
        path = simpledialog.askstring("Run File", "Executable/script path inside client root:")
        if path is None:
            return
        args_text = simpledialog.askstring("Run File", "Arguments separated by spaces:", initialvalue="") or ""
        args = [arg for arg in args_text.split() if arg]
        try:
            result = self.server.request(client_id, "run_file", {"path": path, "args": args})
            self.write_output(json.dumps(result["result"], indent=2, ensure_ascii=False) + "\n")
        except Exception as exc:
            messagebox.showerror("Run File", str(exc))

    def clear_output(self) -> None:
        self.output.delete("1.0", tk.END)

    def write_output(self, text: str) -> None:
        self.output.insert(tk.END, text)
        if not text.endswith("\n"):
            self.output.insert(tk.END, "\n")
        self.output.see(tk.END)

    def _refresh_clients_periodically(self) -> None:
        if self.server.running:
            self.refresh_clients()
        self.root.after(2000, self._refresh_clients_periodically)


def main() -> None:
    try:
        app = RemoteAdminGui()
    except Exception:
        error_path = Path(__file__).resolve().parents[2] / "gui_startup_error.log"
        error_path.write_text(traceback.format_exc(), encoding="utf-8")
        raise

    def on_close() -> None:
        try:
            app.server.stop()
        except Exception:
            pass
        app.root.destroy()

    app.root.protocol("WM_DELETE_WINDOW", on_close)
    app.root.mainloop()


if __name__ == "__main__":
    main()
