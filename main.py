import subprocess
import os
import shutil
import time
import socket
import urllib.request
import psutil
from textual.app import App
from textual.screen import ModalScreen
from textual.widgets import DataTable, Footer, Header, Static, TabbedContent, TabPane

PROTECTED = {
    "systemd",
    "plasmashell",
    "kwin_wayland",
    "kwin_wayland_wrapper",
    "kwin_x11",
    "ksmserver",
    "Xorg",
    "Xwayland",
    "sddm",
    "dbus-daemon",
    "dbus-broker",
}

CACHES = ["~/.cache/thumbnails", "~/.cache/pip", "~/.cache/yay", "~/.cache/paru"]

def folder_size(path):
    total = 0
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if not os.path.ismount(os.path.join(root, d))]
        for name in files:
            try:
                total += os.lstat(os.path.join(root, name)).st_size
            except OSError:
                pass
    return total

# Task manager - kill popup
class ConfirmKill(ModalScreen):
    BINDINGS = [("y", "y"), ("n", "n")]

    def __init__(self, process_name):
        super().__init__()
        self.process_name = process_name

    def compose(self):
        yield Static(f"Kill all {self.process_name} processes? (y/n)", markup=False)

    def action_y(self):
        self.dismiss(True)

    def action_n(self):
        self.dismiss(False)

class ConfirmDelete(ConfirmKill):
    def compose(self):
        yield Static(f"Move {self.process_name} to trash? (y/n)", markup=False)

class ConfirmClean(ConfirmKill):
    def compose(self):
        yield Static(self.process_name, markup=False)

class Multitool(App):
    TITLE = "multitool"
    BINDINGS = [
        ("1", "show_tab('tasks')", "Show Tasks"),
        ("2", "show_tab('disk')", "Show Disk"),
        ("3", "show_tab('network')", "Show Network"),
        ("k", "ask_kill", "Kill"),
        ("d", "ask_delete", "Delete"),
        ("r", "refresh_list", "Refresh"),
        ("e", "ask_empty_trash", "Empty Trash"),
        ("c", "ask_clear_cache", "Clear Cache"),
        ("p", "next_partition", "Partition"),
        ("q", "quit", "Quit")
    ]

    # TUI - switching tabs
    def action_show_tab(self, tab):
        self.query_one(TabbedContent).active = tab

    # Task manager - kill.
    def action_ask_kill(self):
        tab = self.query_one(TabbedContent).active
        if tab not in ("tasks", "network"):
            return

        table = self.query_one(DataTable)
        if tab == "network":
            table = self.query_one("#ports", DataTable)
        if table.row_count == 0:
            return

        name, pid, memory = table.get_row_at(table.cursor_row)

        if name in PROTECTED:
            self.notify(f"Cannot kill protected process {name}", severity="error")
            return

        def finish(confirmed):
            if not confirmed:
                return
            for process in psutil.process_iter(["name"]):
                if process.info["name"] != name or process.pid == os.getpid():
                    continue
                try:
                    process.terminate()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    self.notify(f"Could not kill {name}", severity="error")
            self.notify(f"Asked {name} to close")
            self.set_timer(1, self.action_refresh_list)

        self.push_screen(ConfirmKill(name), finish)

    # Disk tab - move to trash
    def action_ask_delete(self):
        if self.query_one(TabbedContent).active != "disk":
            return

        table = self.query_one("#folders", DataTable)
        if table.row_count == 0:
            return

        if self.current_path != os.path.expanduser("~"):
            self.notify("Deleting only works in your home folder", severity="warning")
            return

        name, size = table.get_row_at(table.cursor_row)
        row_key = table.coordinate_to_cell_key(table.cursor_coordinate).row_key

        if name.startswith("."):
            self.notify(f"{name} is protected", severity="warning")
            return

        path = os.path.join(os.path.expanduser("~"), name)

        def finish(confirmed):
            if not confirmed:
                return
            result = subprocess.run(["gio", "trash", path], capture_output=True)
            if result.returncode != 0:
                self.notify(f"Could not move {name} to the Trash", severity="error")
                return
            table.remove_row(row_key)
            self.notify(f"Moved {name} to the Trash")

        self.push_screen(ConfirmDelete(name), finish)

    # Disk tab - cleaning - 5 minutes before new year, yet im still writing because i have nothing to do lmao..
    def action_ask_empty_trash(self):
        if self.query_one(TabbedContent).active != "disk":
            return

        def finish(confirmed):
            if not confirmed:
                return
            shutil.rmtree(os.path.expanduser("~/.local/share/Trash"), ignore_errors=True)
            self.notify("Trash emptied")
            self.reload_disk()

        self.push_screen(ConfirmClean("Empty the Trash? This cannot be undone. (y/n)"), finish)

    def action_ask_clear_cache(self):
        if self.query_one(TabbedContent).active != "disk":
            return

        def finish(confirmed):
            if not confirmed:
                return
            for path in CACHES:
                shutil.rmtree(os.path.expanduser(path), ignore_errors=True)
            self.notify("Cache cleared")
            self.reload_disk()

        self.push_screen(ConfirmClean("Clear thumbnail, pip, yay and paru caches? (y/n)"), finish)

    def reload_disk(self):
        self.query_one("#disk_text", Static).update(self.disk_text())
        table = self.query_one("#folders", DataTable)
        table.clear()
        table.loading = True
        self.run_worker(self.load_folders, thread=True)

    def action_next_partition(self):
        if self.query_one(TabbedContent).active != "disk":
            return

        places = [os.path.expanduser("~")]
        for part in psutil.disk_partitions():
            if part.mountpoint not in places and not part.mountpoint.startswith("/boot"):
                places.append(part.mountpoint)

        position = places.index(self.current_path)
        self.current_path = places[(position + 1) % len(places)]
        self.query_one("#location", Static).update(f"Showing: {self.current_path}")
        self.reload_disk()

    # TUI - tabs layout
    def compose(self):
        yield Header()

        with TabbedContent():
            with TabPane("Tasks", id="tasks"):
                yield Static("Tasks content appears here, interesting")
                yield DataTable(cursor_type="row")

            with TabPane("Disk", id="disk"):
                yield Static(self.disk_text(), id="disk_text")
                yield Static("Disk cleaner appears here, also interesting")
                yield Static(f"Showing: {os.path.expanduser('~')}", id="location")
                yield DataTable(id="folders", cursor_type="row")

            with TabPane("Network", id="network"):
                yield Static("Network info appears here, AGIAN interesting")
                yield Static("Loading...", id="network_text", markup=False)
                yield DataTable(id="ports", cursor_type="row")

        yield Footer()

    # task manager - bimbimbambam
    def on_mount(self):
        table = self.query_one(DataTable)
        columns = table.add_columns("Name", "PID", "Memory (MB)")

        self.memory_column = columns[2]
        self.action_refresh_list()
        table.focus()

        folder = self.query_one("#folders", DataTable)
        folder.add_columns("Folder", "Size (GB)")
        folder.loading = True
        self.current_path = os.path.expanduser("~")
        self.run_worker(self.load_folders, thread=True)
        self.query_one("#ports", DataTable).add_columns("Name", "PID", "Port")
        self.run_worker(self.load_network, thread=True)

    def action_refresh_list(self):
        if self.query_one(TabbedContent).active == "network":
            self.query_one("#network_text", Static).update("Loading...")
            self.run_worker(self.load_network, thread=True)
            return

        table = self.query_one(DataTable)
        table.clear()

        for process in psutil.process_iter(["name", "pid", "memory_info"]):
            memory = process.info["memory_info"]
            if memory is None:
                continue
            megabytes = round(memory.rss / 1024 / 1024)
            table.add_row(process.info["name"], process.info["pid"], megabytes, key=str(process.info["pid"]))

        table.sort(self.memory_column, reverse=True)

    def load_folders(self):
        path = self.current_path
        sizes = []
        try:
            for entry in os.scandir(path):
                if entry.is_dir(follow_symlinks=False) and not os.path.ismount(entry.path):
                    sizes.append((folder_size(entry.path), entry.name))
        except OSError:
            pass
        sizes.sort(reverse=True)
        self.call_from_thread(self.show_folders, path, sizes)

    def show_folders(self, path, sizes):
        if path != self.current_path:
            return
        table = self.query_one("#folders", DataTable)
        table.clear()
        for size, name in sizes:
            table.add_row(name, f"{size / 1024 ** 3:.2f}")
        table.loading = False

    # network - sudo pacman -S opsec
    def load_network(self):
        connection = "none"
        try:
            result = subprocess.run(["nmcli", "-t", "-f", "NAME,TYPE", "connection", "show", "--active"], capture_output=True, text=True)
            for line in result.stdout.splitlines():
                name, kind = line.rsplit(":", 1)
                if kind in ("802-11-wireless", "802-3-ethernet"):
                    connection = name
                    break
        except OSError:
            connection = "unknown"

        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as connection_test:
                connection_test.connect(("8.8.8.8", 80))
                local_ip = connection_test.getsockname()[0]
        except OSError:
            local_ip = "not connected"

        if connection in ("none", "unknown"):
            for interface, addresses in psutil.net_if_addrs().items():
                if any(address.address == local_ip for address in addresses):
                    connection = interface

        try:
            with urllib.request.urlopen("https://api.ipify.org", timeout=5) as response:
                public_ip = response.read().decode()
        except OSError:
            public_ip = "not available"

        try:
            start = time.time()
            with socket.create_connection(("1.1.1.1", 443), timeout=3):
                internet = f"working ({(time.time() - start) * 1000:.0f} ms)"
        except OSError:
            internet = "not working"

        text = f"Connection: {connection}\nLocal IP: {local_ip}\nPublic IP: {public_ip}\nInternet: {internet}"
        self.call_from_thread(self.show_network, text)

    def show_network(self, text):
        self.query_one("#network_text", Static).update(text)
        self.show_ports()

    def show_ports(self):
        table = self.query_one("#ports", DataTable)
        table.clear()
        seen = []

        for connection in psutil.net_connections(kind="inet"):
            if connection.status != psutil.CONN_LISTEN or connection.pid is None:
                continue
            row = (connection.pid, connection.laddr.port)
            if row in seen:
                continue
            seen.append(row)

            try:
                name = psutil.Process(connection.pid).name()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
            table.add_row(name, connection.pid, connection.laddr.port)

    def disk_text(self):
        gb = 1024 ** 3
        lines = []
        seen = []

        for part in psutil.disk_partitions():
            if part.device in seen or part.mountpoint.startswith("/boot"):
                continue
            seen.append(part.device)

            try:
                disk = psutil.disk_usage(part.mountpoint)
            except OSError:
                continue

            lines.append(f"{part.mountpoint}: used {disk.used / gb:.0f} GB of {disk.total / gb:.0f} GB, {disk.free / gb:.0f} GB free")

        return "\n".join(lines)

if __name__ == "__main__":
    Multitool().run()