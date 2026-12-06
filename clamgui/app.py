from pathlib import Path
from minui import App

UI_FILE = Path(__file__).with_name("ui.xml")


def greet(app):
    app.set("out", f"Hello, {app.get('name')}!")


def main():
    App.from_file(UI_FILE, handlers={"greet": greet}).run()
