"""Helpers for driving a minui app from a test, with no human at the keyboard.

These go through the real widgets - clicking a Button runs the same command
tkinter would run on a real click - so a test exercises your markup and your
handlers together, not just the handler functions.

    from minui.testing import click, launch, run_tests, set_text, text_of

    def start():
        return launch(create_app())

    def test_adding_a_guest(app):
        set_text(app, "name", "Ada Lovelace")
        click(app, "add")
        assert "Ada Lovelace" in text_of(app, "guests[2].label")

    if __name__ == "__main__":
        sys.exit(run_tests(setup=start))

A window does open while the test runs: tkinter needs a real one to lay out
and draw. Nothing types into it, so leave it alone until the test finishes.
"""

import argparse
import inspect
import os
import sys
import time
import tkinter as tk

# Tests run slowly on purpose, so a student can watch the window and see each
# click and keystroke land. Set it to 0 (or pass --fast in the example) when
# you just want the result.
DEFAULT_DELAY = 0.4

_delay = float(os.environ.get("MINUI_TEST_DELAY", DEFAULT_DELAY))
_trace = _delay > 0


def set_delay(seconds, trace=None):
    """How long to pause after each action, in seconds. 0 runs flat out.

    While a delay is set, each action also prints what it did, so the console
    and the window tell the same story. Pass trace=False to keep the pause
    without the printing.
    """
    global _delay, _trace
    _delay = max(0.0, float(seconds))
    _trace = (_delay > 0) if trace is None else bool(trace)
    return _delay


def delay():
    """The current pause between actions."""
    return _delay


def pump(app, note=None):
    """Process everything queued - layout, redraws, callbacks - then pause.

    The pause keeps pumping events rather than sleeping through them, so the
    window stays responsive and visibly repaints while a student watches.
    """
    if note and _trace:
        print(f"       . {note}")
    try:
        app.window.update()
        if _delay:
            deadline = time.monotonic() + _delay
            while True:
                left = deadline - time.monotonic()
                if left <= 0:
                    break
                app.window.update()
                time.sleep(min(0.02, left))
    except tk.TclError:
        pass          # the window has gone; nothing left to pump


def launch(app):
    """Open an app for testing: build its window and let it settle.

        app = launch(create_app())

    This is build() plus a first pump(), which is the only pump a test
    normally needs - every helper below pumps for you after it acts.
    """
    app.build()
    pump(app)
    return app


def click(app, element_id):
    """Press a Button (or any widget with an invoke command), as a click does."""
    widget = app.element(element_id).widget
    if not hasattr(widget, "invoke"):
        raise TypeError(f'"{element_id}" is a {widget.winfo_class()}, which cannot be clicked')
    widget.invoke()
    pump(app, f'click "{element_id}"')


def set_text(app, element_id, text):
    """Type into a TextField. Fires on_change, exactly as typing does.

    With a delay set, the text arrives a character at a time so it looks like
    someone typing; with no delay it is written in one go.
    """
    if _delay and text:
        # Build the text up one character at a time, so it looks typed. Going
        # straight to the first character avoids blanking the field and
        # flashing its placeholder on the way.
        element = app.element(element_id)
        for index in range(1, len(text) + 1):
            element.set_value(text[:index])
            app.window.update()
            time.sleep(min(_delay / len(text), 0.08))
    else:
        app.set(element_id, text)
    pump(app, f'type "{text}" into "{element_id}"')


def toggle(app, element_id):
    """Click a CheckBox: flips it and fires on_change."""
    app.element(element_id).widget.invoke()
    pump(app, f'toggle "{element_id}"')


def check(app, element_id, value=True):
    """Put a CheckBox into a known state, clicking only if it needs to move."""
    if bool(app.get(element_id)) != bool(value):
        toggle(app, element_id)


def text_of(app, element_id):
    """Whatever the element currently reads as."""
    return app.get(element_id)


def visible(app, element_id):
    """True when the element and every container above it are on display.

    This walks the packing chain rather than asking tkinter whether pixels are
    on screen, so it still gives the right answer for a window that is behind
    another one or has not been drawn yet.
    """
    widget = app.element(element_id).widget
    while widget is not None and widget is not app.window:
        try:
            if not widget.winfo_manager():
                return False
        except tk.TclError:
            return False
        widget = widget.master
    return True


def row(app, list_id, index):
    """One <List> row's elements, as a dict of id -> Element."""
    return app.element(list_id).row(index)


def click_in_row(app, list_id, index, element_id):
    """Press a Button that a <List> built inside one of its rows."""
    row(app, list_id, index)[element_id].widget.invoke()
    pump(app, f'click "{element_id}" in {list_id} row {index}')


def scroll_to_bottom(app, element_id):
    """Scroll a <Scroll> to the end of its content."""
    app.element(element_id).scroll_to_bottom()
    pump(app, f'scroll "{element_id}" to the bottom')


def scroll_to_top(app, element_id):
    """Scroll a <Scroll> back to the start."""
    app.element(element_id).scroll_to_top()
    pump(app, f'scroll "{element_id}" to the top')


def scroll_position(app, element_id):
    """How far down a <Scroll> is, from 0.0 (top) to 1.0 (bottom)."""
    return app.element(element_id).canvas.yview()[0]


def rows_of(app, list_id):
    """How many rows a <List> is currently showing."""
    return len(app.element(list_id).rows)


# ---------------------------------------------------------------------------
# Running a file of tests
# ---------------------------------------------------------------------------

def run_tests(setup, tests=None, argv=None, description=None):
    """Run the tests in a file, with the usual options handled for you.

        if __name__ == "__main__":
            sys.exit(run_tests(setup=start))

    `setup` is called once and must return a launched app. `tests` defaults to
    every function named test_* in the file that called this, in the order
    they are written; each is called with the app.

    Options parsed from the command line:

        --delay SECONDS   pause after each action so you can watch
        --fast            no pauses, for CI

    Returns an exit code: 0 when everything passed, 1 otherwise.
    """
    caller = inspect.stack()[1].frame.f_globals
    if tests is None:
        tests = [
            value for name, value in caller.items()
            if name.startswith("test_") and callable(value)
            and getattr(value, "__module__", None) == caller.get("__name__")
        ]
    if description is None:
        description = (caller.get("__doc__") or "").strip().splitlines()
        description = description[0] if description else "Drive an app's UI."

    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "--delay", type=float, default=DEFAULT_DELAY, metavar="SECONDS",
        help=f"pause after each action so you can watch (default: {DEFAULT_DELAY})",
    )
    parser.add_argument(
        "--fast", action="store_true", help="no pauses; run as quickly as possible",
    )
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    set_delay(0 if args.fast else args.delay)

    if not tests:
        print("no tests found (they must be named test_*)")
        return 1

    if _delay:
        print(f"Watching at {_delay}s per step - pass --fast to skip the pauses.\n")

    app = setup()
    failures = 0
    try:
        for test in tests:
            if _delay:
                print(f"  {test.__name__}")
            try:
                test(app)
                print(f"  ok   {test.__name__}")
            except AssertionError as error:
                failures += 1
                print(f"  FAIL {test.__name__}: {error}")
            except Exception as error:
                # A test that breaks outright - a missing id, say - is
                # reported like any other failure instead of ending the run.
                failures += 1
                print(f"  ERROR {test.__name__}: {type(error).__name__}: {error}")
    finally:
        try:
            app.window.destroy()
        except (tk.TclError, AttributeError):
            pass

    print(f"\n{len(tests) - failures} passed, {failures} failed")
    return 1 if failures else 0
