"""An example of testing a minui app by driving its UI.

Run it with:  uv run examples/test_demo.py

It runs slowly on purpose: each click and keystroke pauses so you can watch the
window and see what the test is doing. Options:

    uv run examples/test_demo.py              # watch it, ~0.4s per step
    uv run examples/test_demo.py --delay 1    # slower still
    uv run examples/test_demo.py --fast       # no pauses, for CI

The tests share one app and run in order, which keeps the example short: each
one builds on the state the last one left behind.

A window opens while this runs. That is normal - tkinter needs a real window to
lay widgets out. Do not touch it; it closes itself at the end.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from demo import create_app
from minui.testing import (
    check, click, click_in_row, launch, rows_of, run_tests, scroll_position,
    scroll_to_bottom, scroll_to_top, set_text, text_of, visible,
)


def start():
    """Open the real demo, with a guest list we control.

    Nothing about the app is rebuilt here: create_app() is the same function
    demo.py runs, with the same markup and the same handlers, so a test
    exercises the app as shipped.
    """
    return launch(create_app(guests=[
        {"name": "Grace Hopper", "seat": 1},
        {"name": "Alan Turing", "seat": 2},
    ]))


def test_typing_a_name_updates_the_greeting(app):
    set_text(app, "name", "Ada Lovelace")
    assert text_of(app, "greeting") == "Hello, Ada Lovelace!", text_of(app, "greeting")

    set_text(app, "name", "")
    assert text_of(app, "greeting") == "Start typing a name..."


def test_the_vip_checkbox_reveals_the_note(app):
    assert not visible(app, "vip_note"), "the note should start hidden"
    check(app, "vip", True)
    assert visible(app, "vip_note"), "<If> should reveal the note"
    assert text_of(app, "status") == "VIP mode on."

    check(app, "vip", False)
    assert not visible(app, "vip_note")


def test_adding_a_guest_adds_a_row(app):
    before = rows_of(app, "guests")

    set_text(app, "name", "Katherine Johnson")
    click(app, "add")

    assert rows_of(app, "guests") == before + 1, (
        f"expected {before + 1} rows, got {rows_of(app, 'guests')}"
    )
    assert text_of(app, "guests[2].label") == "2. Katherine Johnson - seat 3", (
        f"unexpected row text: {text_of(app, 'guests[2].label')!r}"
    )
    assert text_of(app, "name") == "", "the field should be cleared after adding"
    assert "3 guests" in text_of(app, "status")


def test_adding_a_vip_marks_the_name(app):
    check(app, "vip", True)
    set_text(app, "name", "Mary Jackson")
    click(app, "add")
    assert "* Mary Jackson" in text_of(app, "guests[3].label"), (
        f"VIP marker missing: {text_of(app, 'guests[3].label')!r}"
    )
    check(app, "vip", False)


def test_a_rows_remove_button_removes_that_row(app):
    before = rows_of(app, "guests")
    second = text_of(app, "guests[1].label")

    click_in_row(app, "guests", 1, "remove")

    assert rows_of(app, "guests") == before - 1
    labels = [text_of(app, f"guests[{i}].label") for i in range(rows_of(app, "guests"))]
    assert second not in labels, f"{second} should be gone, got {labels}"


def test_each_row_has_its_own_checkbox(app):
    check(app, "guests[0].here", True)
    assert app.get("guests[0].here") is True, "the clicked box should be ticked"
    assert app.get("guests[1].here") is False, "rows must not share state"
    assert "checked in" in text_of(app, "status")


def test_the_list_scrolls_as_it_grows(app):
    scroll = app.element("guest_scroll")
    viewport = scroll.canvas.winfo_height()

    for name in ("Dorothy Vaughan", "Annie Easley", "Melba Roy", "Evelyn Boyd"):
        set_text(app, "name", name)
        click(app, "add")

    content = scroll.inner.winfo_height()
    assert content > viewport, (
        f"content ({content}px) should outgrow the {viewport}px viewport"
    )

    scroll_to_bottom(app, "guest_scroll")
    assert scroll_position(app, "guest_scroll") > 0, "the view should have moved down"

    scroll_to_top(app, "guest_scroll")
    assert scroll_position(app, "guest_scroll") == 0, "the view should be back at the top"


def test_the_nav_buttons_switch_screens(app):
    click(app, "nav_about")
    assert app.current_screen == "About"
    assert not visible(app, "guests[0].label"), "the guests screen should be hidden"
    assert visible(app, "status"), "elements outside a screen stay put"

    click(app, "nav_guests")
    assert app.current_screen == "Guests"
    assert visible(app, "guests[0].label")


def test_an_empty_name_is_rejected(app):
    before = rows_of(app, "guests")
    set_text(app, "name", "")
    click(app, "add")
    assert rows_of(app, "guests") == before, (
        f"an empty name should add nothing, but rows went {before} -> {rows_of(app, 'guests')}"
    )
    assert text_of(app, "status") == "Type a name first.", (
        f"unexpected status: {text_of(app, 'status')!r}"
    )


if __name__ == "__main__":
    # Finds every test_* function above, runs them against one app, and
    # handles --delay / --fast.
    sys.exit(run_tests(setup=start))
