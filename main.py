from textual.app import App
from textual.widgets import Footer, Header, Static, TabbedContent, TabPane

class Multitool(App):
    TITLE = "multitool"
    BINDINGS = [
        ("1", "show_tab('tasks')", "Show Tasks"),
        ("2", "show_tab('disk')", "Show Disk"),
        ("3", "show_tab('network')", "Show Network"),
        ("q", "quit", "Quit")
    ]

    def action_show_tab(self, tab):
        self.query_one(TabbedContent).active = tab
        
    def compose(self):
        yield Header()

        with TabbedContent():

            with TabPane("Tasks", id="tasks"):
                yield Static("Tasks content appears here, interesting")

            with TabPane("Disk", id="disk"):
                yield Static("Disk cleaner appears here, also interesting")

            with TabPane("Network", id="network"):
                yield Static("Network info appears here, AGIAN interesting")
        yield Footer()

if __name__ == "__main__":
    Multitool().run()
