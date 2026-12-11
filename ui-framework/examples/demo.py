"""Run with:  uv run examples/demo.py     (NOT the macOS system python3 - see README)

Shows the two things every minui app does:

  * read a value from a control   ->  app.get("name")
  * update the UI in response     ->  app.set("greeting", ...)

plus <List>, which repeats the elements nested inside it once per item in a
Python list (a handler used inside a <List> is called with (app, item)), and
<Screen>, a named group of elements that can be swapped in and out.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from minui import App

# The Python list behind <List for="guests">. Items can be anything; these are
# dicts, so the markup can say {name} and {seat}.
GUESTS = [
    {"name": "Grace Hopper", "seat": 1},
    {"name": "Alan Turing", "seat": 2},
]

HERE = os.path.dirname(os.path.abspath(__file__))
MARKUP = os.path.join(HERE, "demo.xml")


def show_guests(app):
    """Switching screens is one call; it hides whichever screen was showing."""
    app.show_screen("Guests")


def show_about(app):
    app.show_screen("About")


def on_name_typed(app):
    """Fires on every keystroke: read the field, update a label."""
    name = app.get("name")
    app.set("greeting", f"Hello, {name}!" if name else "Start typing a name...")


def on_vip_toggled(app):
    """Read a CheckBox the same way you read a TextField."""
    app.set("status", "VIP mode on." if app.get("vip") else "VIP mode off.")


def add_guest(app):
    name = app.get("name")
    if not name:
        app.set("status", "Type a name first.")
        return

    guests = app.element("guests")
    if any(g["name"] == name for g in guests.items()):
        app.set("status", f"{name} is already on the list.")
        return

    label = f"* {name}" if app.get("vip") else name
    # Rebuilding the rows is just handing the List a new Python list.
    guests.set_items(guests.items() + [{"name": label, "seat": len(guests.items()) + 1}])
    app.set("name", "")
    app.set("greeting", "Start typing a name...")
    _report(app, f"Added {name}.")


def remove_guest(app, guest):
    """Used inside the <List>, so it receives the item for that row."""
    guests = app.element("guests")
    guests.set_items([g for g in guests.items() if g is not guest])
    _report(app, f"Removed {guest['name']}.")


def on_arrival(app, guest):
    """A control nested in a row also knows its item."""
    app.set("status", f"{guest['name']} checked in.")


def _report(app, message):
    count = len(app.element("guests").items())
    app.set("status", f"{message} {count} guest{'' if count == 1 else 's'}.")


# Every handler the markup names, in one place so that anything building this
# app - including the tests - wires it up the same way.
HANDLERS = {
    "show_guests": show_guests,
    "show_about": show_about,
    "on_name_typed": on_name_typed,
    "on_vip_toggled": on_vip_toggled,
    "add_guest": add_guest,
    "remove_guest": remove_guest,
    "on_arrival": on_arrival,
}


def create_app(guests=None):
    """Build the demo app, ready to run() or build().

    `guests` replaces the starting guest list, which is what the tests use to
    begin from a known state. It is copied, so an app can add and remove
    guests without editing the list it was handed.
    """
    if guests is None:
        guests = GUESTS
    app = App.from_file(
        MARKUP,
        handlers=HANDLERS,
        data={"guests": [dict(guest) for guest in guests]},
    )
    # Screens start hidden, so pick the one to open on.
    app.show_screen("Guests")
    return app


if __name__ == "__main__":
    create_app().run()
