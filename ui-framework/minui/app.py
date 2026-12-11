"""The App object: takes markup plus handlers, shows a window.

Typical use:

    from minui import App

    def greet(app):
        app.set("message", f"Hello, {app.get('name')}!")

    App.from_file("ui.xml", handlers={"greet": greet}).run()
"""

import tkinter as tk
from tkinter import ttk

from .elements import Screen, attach_gradient
from .parser import parse, parse_file


class App:
    def __init__(self, markup=None, handlers=None, data=None, _parsed=None):
        if _parsed is None:
            _parsed = parse(markup)
        self.roots, self.config = _parsed
        self.handlers = handlers or {}
        self.data = data if data is not None else {}   # lists for <List for="...">
        self.by_id = {}          # id attribute -> Element
        self.screens = {}        # name attribute -> Screen element
        self.conditionals = []   # every <If>, refreshed together
        self.window = None
        self._container = None
        self._pending_screen = None   # show_screen() called before build()

    @classmethod
    def from_file(cls, path, handlers=None, data=None):
        return cls(handlers=handlers, data=data, _parsed=parse_file(path))

    # --- reading and writing widget values --------------------------------
    def get(self, element_id):
        """Current value of the element with that id."""
        return self._lookup(element_id).get_value()

    def set(self, element_id, value):
        """Set the value of the element with that id."""
        self._lookup(element_id).set_value(value)

    def element(self, element_id):
        """The Element object itself, if you need the raw tkinter widget."""
        return self._lookup(element_id)

    def values(self):
        """Every id'd element's value, as a dict. Handy for forms."""
        return {
            key: el.get_value()
            for key, el in self.by_id.items()
            if el.widget is not None          # skip anything not built yet
        }

    def _lookup(self, element_id):
        try:
            return self.by_id[element_id]
        except KeyError:
            known = ", ".join(sorted(self.by_id)) or "(none)"
            raise KeyError(f'no element with id "{element_id}"; ids in use: {known}')

    # --- conditionals -------------------------------------------------------
    def refresh(self):
        """Re-check every <If> and show or hide its content.

        <If> follows TextFields and CheckBoxes by itself. Call this after
        changing something it cannot watch, such as a list in `data`.
        """
        alive = []
        for conditional in self.conditionals:
            # Rows rebuilt by a <List> leave destroyed widgets behind.
            if not conditional.outer.winfo_exists():
                continue
            conditional.refresh()
            alive.append(conditional)
        self.conditionals = alive

    # --- screens ----------------------------------------------------------
    def show_screen(self, name):
        """Show one <Screen> and hide every other one.

        Screens start hidden, so the usual pattern is to pick the first one
        before handing over to tkinter:

            app = App.from_file("ui.xml", handlers=...)
            app.show_screen("Main")
            app.run()

        Calling it before the window is built (as above) is fine - the choice
        is applied once the widgets exist.
        """
        known = self._screen_names()
        if name not in known:
            listed = ", ".join(sorted(known)) or "(none)"
            raise KeyError(f'no screen named "{name}"; screens in the markup: {listed}')

        if self.window is None:
            self._pending_screen = name
            return

        for screen_name, screen in self.screens.items():
            screen.show() if screen_name == name else screen.hide()
        self._fit_to_contents()

    @property
    def current_screen(self):
        """The name of the screen on display, or None when none is."""
        for name, screen in self.screens.items():
            if screen.visible:
                return name
        return None

    def _screen_names(self):
        """Screen names in the markup, available before the window is built."""
        if self.screens:
            return set(self.screens)
        found = set()

        def walk(element):
            if isinstance(element, Screen) and element.name:
                found.add(element.name)
            if element.TEMPLATE_CHILDREN:
                return
            for child in element.children:
                walk(child)

        for root in self.roots:
            walk(root)
        return found

    # --- building and running ---------------------------------------------
    def build(self):
        """Create the window and all the widgets, without starting the loop."""
        self.window = tk.Tk()
        self.window.title(self.config.get("title", "minui app"))

        width = self.config.get("width")
        height = self.config.get("height")
        if width and height:
            self.window.geometry(f"{width}x{height}")

        # <App theme="clam"> switches the ttk theme. This matters for colors:
        # macOS's default "aqua" theme draws some native widgets itself and
        # ignores background_color on them, while "clam" honors it everywhere.
        theme = self.config.get("theme")
        if theme:
            style = ttk.Style(master=self.window)
            if theme not in style.theme_names():
                raise ValueError(
                    f'<App theme="{theme}"> is not available here; '
                    f"choose one of: {', '.join(style.theme_names())}"
                )
            style.theme_use(theme)

        container = ttk.Frame(self.window, padding=8)
        background = self.config.get("background_color")
        if background:
            try:
                self.window.winfo_rgb(background)
            except tk.TclError:
                raise ValueError(
                    f'<App background_color="{background}"> is not a color Tk '
                    f'understands; try a name like "white" or a hex value like "#ffffff"'
                ) from None
            self.window.configure(background=background)
            style_name = "minuiApp.TFrame"
            ttk.Style(master=self.window).configure(style_name, background=background)
            container.configure(style=style_name)

        gradient = self.config.get("background_gradient")
        if gradient:
            attach_gradient(
                container,
                gradient,
                self.config.get("gradient_direction") == "horizontal",
                self.roots,
                owner="<App>",
            )

        container.pack(fill=tk.BOTH, expand=True)

        for root in self.roots:
            self._register(root)
            root.build(container).pack(fill=tk.BOTH, expand=True)

        self._container = container

        # Every <If> waits until the whole tree exists, because the value it
        # depends on may live in an element built after it.
        for conditional in self.conditionals:
            conditional.bind_source()
        self.refresh()

        # Screens are hidden until someone picks one.
        for screen in self.screens.values():
            screen.hide()
        if self._pending_screen is not None:
            self.show_screen(self._pending_screen)
            self._pending_screen = None

        # Let the window settle on the size its contents ask for, and make sure
        # it comes up in front rather than behind the terminal.
        self._fit_to_contents()
        self.window.lift()
        self.window.attributes("-topmost", True)
        # Guarded: a window closed within the delay would otherwise make this
        # callback fire on a destroyed widget and print a Tcl error.
        self.window.after(100, self._drop_topmost)

        return self.window

    def _register(self, element):
        """Walk the tree, give every element a reference to us and index ids."""
        element.app = self
        if element.id:
            if element.id in self.by_id:
                raise KeyError(f'duplicate id "{element.id}" in the markup')
            self.by_id[element.id] = element

        if isinstance(element, Screen):
            if not element.name:
                raise KeyError('<Screen> needs a name="..."')
            if element.name in self.screens:
                raise KeyError(f'duplicate screen name "{element.name}" in the markup')
            self.screens[element.name] = element

        # A <List>'s children are an unbuilt template, repeated per item. The
        # List registers each row's ids itself, scoped as "guests[0].label".
        if element.TEMPLATE_CHILDREN:
            return
        for child in element.children:
            self._register(child)

    def _drop_topmost(self):
        # The window may already be gone - another App's root can keep the Tcl
        # interpreter alive long enough for this to fire after our destroy().
        try:
            if self.window is not None and self.window.winfo_exists():
                self.window.attributes("-topmost", False)
        except tk.TclError:
            pass

    def _fit_to_contents(self):
        """Grow the window if what is on display needs more room than it has."""
        self.window.update_idletasks()
        self.window.minsize(
            self._container.winfo_reqwidth(), self._container.winfo_reqheight()
        )

    def run(self):
        """Build the window and hand control to tkinter."""
        if self.window is None:
            self.build()
        self.window.mainloop()
