from textual.app import App
from textual.widgets import Footer, Header

class Multitool(App):
    TITLE = "multitool"
    BINDINGS = [("q", "quit", "Quit")]

    def compose(self):
        yield Header()
        yield Footer()

if __name__ == "__main__":
    Multitool().run()