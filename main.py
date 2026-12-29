import os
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


class Multitool(App):
    TITLE = "multitool"
    BINDINGS = [
        ("1", "show_tab('tasks')", "Show Tasks"),
        ("2", "show_tab('disk')", "Show Disk"),
        ("3", "show_tab('network')", "Show Network"),
        ("k", "ask_kill", "Kill"),
        ("r", "refresh_list", "Refresh"),
        ("q", "quit", "Quit"),
    ]

    # TUI - switching tabs
    def action_show_tab(self, tab):
        self.query_one(TabbedContent).active = tab

    # Task manager - kill.
    def action_ask_kill(self):
        if self.query_one(TabbedContent).active != "tasks":
            return

        table = self.query_one(DataTable)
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

    # TUI - tabs layout
    def compose(self):
        yield Header()

        with TabbedContent():
            with TabPane("Tasks", id="tasks"):
                yield Static("Tasks content appears here, interesting")
                yield DataTable(cursor_type="row")

            with TabPane("Disk", id="disk"):
                yield Static(self.disk_text())
                yield Static("Disk cleaner appears here, also interesting")

            with TabPane("Network", id="network"):
                yield Static("Network info appears here, AGIAN interesting")

        yield Footer()

    # task manager - a sort of death note
    def on_mount(self):
        table = self.query_one(DataTable)
        columns = table.add_columns("Name", "PID", "Memory (MB)")

        self.memory_column = columns[2]
        self.action_refresh_list()
        table.focus()

    def action_refresh_list(self):
        table = self.query_one(DataTable)
        table.clear()

        for process in psutil.process_iter(["name", "pid", "memory_info"]):
            memory = process.info["memory_info"]
            if memory is None:
                continue
            megabytes = round(memory.rss / 1024 / 1024)
            table.add_row(process.info["name"], process.info["pid"], megabytes, key=str(process.info["pid"]))

        table.sort(self.memory_column, reverse=True)

    def disk_text(self):
        disk = psutil.disk_usage(os.path.expanduser("~"))
        gb = 1024 ** 3
        return f"Used {disk.used / gb:.0f} GB of {disk.total / gb:.0f} GB, {disk.free / gb:.0f} GB free"
if __name__ == "__main__":
    Multitool().run()
