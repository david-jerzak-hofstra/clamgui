"""The widget set.

Every element in the markup maps to one class here. A class does two things:

  1. `__init__`  - remember the attributes and children from the XML.
  2. `build()`   - create the real tkinter widget and return it.

That is the whole framework. Adding a new element means adding one class and
registering it in ELEMENTS at the bottom of this file.
"""

import inspect
import itertools
import string
import tkinter as tk
from tkinter import ttk


def _int(value, default=None):
    """Attributes arrive as strings; turn one into an int when it looks like one."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _bool(value, default=False):
    if value is None:
        return default
    return str(value).strip().lower() in ("1", "true", "yes", "on")


class _NoRow:
    """Sentinel: this element is not inside a <List> row."""
    def __repr__(self):
        return "<not in a list row>"


NO_ROW = _NoRow()

# Styles are named, and names are global, so each styled element takes a fresh one.
_style_ids = itertools.count()


class _RowContext(dict):
    """Resolves {item}, {index} and {field} while rendering one list row."""

    def __init__(self, item, index):
        super().__init__(item=item, index=index)
        self._item = item

    def __missing__(self, key):
        # {name} is shorthand for item["name"] on a dict, or item.name otherwise.
        try:
            if isinstance(self._item, dict):
                return self._item[key]
            return getattr(self._item, key)
        except (KeyError, AttributeError):
            raise KeyError(
                f'"{{{key}}}" does not name anything on list item {self._item!r}'
            ) from None


def _fill(template, context):
    """Substitute {placeholders} in one attribute value or text run."""
    if not isinstance(template, str) or "{" not in template:
        return template
    return string.Formatter().vformat(template, (), context)


class Element:
    """Base class for everything that can appear in the markup."""

    # True when children are a template to be stamped out per item (<List>)
    # rather than widgets built once. The App skips them when indexing ids.
    TEMPLATE_CHILDREN = False

    def __init__(self, attrs, text="", children=None):
        self.attrs = attrs
        self.text = text
        self.children = children or []
        self.app = None        # set by the App when the tree is built
        self.widget = None     # the tkinter widget, once build() has run
        self.row_item = NO_ROW # the <List> item this element was rendered for
        self.row_index = None

    # --- helpers available to every element -------------------------------
    @property
    def id(self):
        return self.attrs.get("id")

    def attr(self, name, default=None):
        return self.attrs.get(name, default)

    def colors(self, background="background", foreground="foreground"):
        """The ttk style options for this element's color attributes.

        `background` / `foreground` name the style options to set, because the
        option differs per widget - an Entry's background is "fieldbackground".
        """
        options = {}
        wanted = (
            ("background_color", background),
            ("foreground_color", foreground),
        )
        for attribute, option in wanted:
            value = self.attr(attribute)
            if value and option:
                self._check_color(value, attribute)
                options[option] = value
        return options

    def _check_color(self, value, attribute):
        """Fail at build time, with the element named, rather than at draw time."""
        try:
            self.app.window.winfo_rgb(value)
        except tk.TclError:
            raise ValueError(
                f'{type(self).__name__} {attribute}="{value}" is not a color '
                f'Tk understands; try a name like "tomato" or a hex value like "#ff6347"'
            ) from None

    def style_with(self, widget, base, options):
        """Put `widget` on its own ttk style carrying `options`.

        Each element gets a uniquely named style, so setting a color on one
        Button does not repaint every other Button in the app.
        """
        if not options:
            return widget
        name = f"minui{next(_style_ids)}.{base}"
        ttk.Style().configure(name, **options)
        widget.configure(style=name)
        return widget

    def handler(self, name):
        """Look up an `onClick="save"` style attribute in the app's handlers."""
        key = self.attrs.get(name)
        if not key:
            return None
        fn = self.app.handlers.get(key)
        if fn is None:
            raise KeyError(
                f'{type(self).__name__} refers to handler "{key}", '
                f"but no such handler was passed to App.run()"
            )
        return fn

    def clone(self):
        """A fresh, unbuilt copy of this element and its children.

        <List> uses this to stamp out one set of widgets per item.
        """
        return type(self)(
            dict(self.attrs),
            text=self.text,
            children=[child.clone() for child in self.children],
        )

    def invoke(self, fn):
        """Call a handler, passing the row item when we are inside a <List>."""
        if self.row_item is NO_ROW:
            return fn(self.app)
        try:
            inspect.signature(fn).bind(self.app, self.row_item)
        except TypeError:
            name = getattr(fn, "__name__", fn)
            raise TypeError(
                f'handler "{name}" is used inside a <List>, so it must accept '
                f"(app, item) - the item is the list entry for that row"
            ) from None
        return fn(self.app, self.row_item)

    # --- the one method subclasses must implement -------------------------
    def build(self, parent):
        raise NotImplementedError

    # --- value protocol: overridden by the input elements -----------------
    def get_value(self):
        return None

    def set_value(self, value):
        pass


# ---------------------------------------------------------------------------
# Containers
# ---------------------------------------------------------------------------

class _Stack(Element):
    """Shared code for the two stacks. `side` decides the direction."""

    side = tk.TOP

    def build(self, parent):
        frame = ttk.Frame(parent, padding=_int(self.attr("padding"), 4))
        self.style_with(frame, "TFrame", self.colors(foreground=None))
        spacing = _int(self.attr("spacing"), 4)
        fill = tk.X if self.side == tk.TOP else tk.Y

        for child in self.children:
            child_widget = child.build(frame)
            child_widget.pack(
                side=self.side,
                padx=spacing if self.side == tk.LEFT else 0,
                pady=spacing if self.side == tk.TOP else 0,
                fill=tk.BOTH if _bool(child.attr("expand")) else fill,
                expand=_bool(child.attr("expand")),
            )

        self.widget = frame
        return frame


class VerticalStack(_Stack):
    """Lays its children out top to bottom."""
    side = tk.TOP


class HorizontalStack(_Stack):
    """Lays its children out left to right."""
    side = tk.LEFT


# ---------------------------------------------------------------------------
# Leaf widgets
# ---------------------------------------------------------------------------

class Text(Element):
    """<Text>hello</Text> - a static label."""

    def build(self, parent):
        self.var = tk.StringVar(value=self.attr("value", self.text))
        label = ttk.Label(
            parent,
            textvariable=self.var,
            wraplength=_int(self.attr("width"), 0) or 0,
        )
        self.style_with(label, "TLabel", self.colors())
        size = _int(self.attr("size"))
        if size or _bool(self.attr("bold")):
            label.configure(
                font=("TkDefaultFont", size or 12,
                      "bold" if _bool(self.attr("bold")) else "normal")
            )
        self.widget = label
        return label

    def get_value(self):
        return self.var.get()

    def set_value(self, value):
        self.var.set(str(value))


class Button(Element):
    """<Button onClick="save">Save</Button>"""

    def build(self, parent):
        on_click = self.handler("onClick")
        button = ttk.Button(
            parent,
            text=self.attr("label", self.text),
            command=(lambda: self.invoke(on_click)) if on_click else None,
        )
        self.style_with(button, "TButton", self.colors())
        if _bool(self.attr("disabled")):
            button.state(["disabled"])
        self.widget = button
        return button

    def get_value(self):
        return self.widget["text"]

    def set_value(self, value):
        self.widget.configure(text=str(value))


class TextField(Element):
    """<TextField id="name" placeholder="Your name"/>"""

    def build(self, parent):
        self.var = tk.StringVar(value=self.attr("value", ""))
        entry = ttk.Entry(
            parent,
            textvariable=self.var,
            width=_int(self.attr("width"), 24),
            show="*" if _bool(self.attr("password")) else "",
        )

        # An Entry's background option is called "fieldbackground".
        self.style_with(entry, "TEntry", self.colors(background="fieldbackground"))
        # The placeholder greys the text out, so remember what to restore.
        self._text_color = self.attr("foreground_color") or "black"

        placeholder = self.attr("placeholder")
        if placeholder and not self.var.get():
            # A hand-rolled placeholder: grey text that clears on focus.
            entry.insert(0, placeholder)
            entry.configure(foreground="grey")

            def on_focus_in(_event):
                if self.var.get() == placeholder:
                    self.var.set("")
                    entry.configure(foreground=self._text_color)

            def on_focus_out(_event):
                if not self.var.get():
                    self.var.set(placeholder)
                    entry.configure(foreground="grey")

            entry.bind("<FocusIn>", on_focus_in)
            entry.bind("<FocusOut>", on_focus_out)
            self._placeholder = placeholder
        else:
            self._placeholder = None

        on_change = self.handler("onChange")
        if on_change:
            self.var.trace_add("write", lambda *_: self.invoke(on_change))

        self.widget = entry
        return entry

    def get_value(self):
        value = self.var.get()
        return "" if value == self._placeholder else value

    def set_value(self, value):
        self.var.set(str(value))
        self.widget.configure(foreground=self._text_color)


class CheckBox(Element):
    """<CheckBox id="agree" checked="true">I agree</CheckBox>"""

    def build(self, parent):
        self.var = tk.BooleanVar(value=_bool(self.attr("checked")))
        on_change = self.handler("onChange")
        box = ttk.Checkbutton(
            parent,
            text=self.attr("label", self.text),
            variable=self.var,
            command=(lambda: self.invoke(on_change)) if on_change else None,
        )
        self.style_with(box, "TCheckbutton", self.colors())
        self.widget = box
        return box

    def get_value(self):
        return self.var.get()

    def set_value(self, value):
        self.var.set(_bool(value))


class Image(Element):
    """<Image src="logo.png" width="120"/>

    tkinter only understands GIF/PNG/PPM on its own. If Pillow is installed we
    use it, which adds JPEG and friends plus real resizing.
    """

    def build(self, parent):
        src = self.attr("src")
        width = _int(self.attr("width"))
        height = _int(self.attr("height"))
        self._photo = None
        error = None

        if not src:
            error = "<Image> needs a src"
        else:
            try:
                self._photo = self._load(src, width, height)
            except Exception as exc:  # a missing file should not kill the app
                error = f"[image: {exc}]"

        if self._photo is None:
            label = ttk.Label(parent, text=error, foreground="red")
            self.style_with(label, "TLabel", self.colors(foreground=None))
        else:
            # Keep our own reference: tkinter does not, and the image would
            # otherwise be garbage collected and show up blank.
            label = ttk.Label(parent, image=self._photo)
            label.image = self._photo
            self.style_with(label, "TLabel", self.colors(foreground=None))

        self.widget = label
        return label

    @staticmethod
    def _load(src, width, height):
        try:
            from PIL import Image as PILImage, ImageTk
        except ImportError:
            photo = tk.PhotoImage(file=src)
            # Without Pillow we can only shrink by whole-number factors.
            if width and photo.width() > width:
                photo = photo.subsample(max(1, photo.width() // width))
            return photo

        image = PILImage.open(src)
        if width or height:
            w = width or int(image.width * (height / image.height))
            h = height or int(image.height * (width / image.width))
            image = image.resize((w, h))
        return ImageTk.PhotoImage(image)


class List(Element):
    """A container that repeats its children once per item in a Python list.

        <List for="guests" spacing="4" empty="Nobody yet.">
          <HorizontalStack>
            <Text>{index}. {item}</Text>
            <Button onClick="remove_guest">Remove</Button>
          </HorizontalStack>
        </List>

    `for` names a key in the `data` dict handed to the App. The children are a
    *template*: they are cloned for every item, with {item}, {index} and - for
    dicts and objects - {field} filled in across their text and attributes.

    A handler named inside the template is called with (app, item), so the
    button above knows which guest it belongs to.
    """

    TEMPLATE_CHILDREN = True

    def build(self, parent):
        key = self.attr("for")
        if not key:
            raise KeyError('<List> needs a for="..." naming a list in the app data')
        if key not in self.app.data:
            known = ", ".join(sorted(self.app.data)) or "(none)"
            raise KeyError(
                f'<List for="{key}"> but no such key was passed to App(data=...); '
                f"keys in use: {known}"
            )
        if not self.children:
            raise ValueError(f'<List for="{key}"> has no children to repeat')

        self.template = list(self.children)
        self.rows = []          # one list of root Elements per item
        self._scoped_ids = []   # ids we registered, so we can drop them again

        self.widget = ttk.Frame(parent, padding=_int(self.attr("padding"), 0))
        self.style_with(self.widget, "TFrame", self.colors(foreground=None))
        self.set_items(self.app.data[key])
        return self.widget

    # --- list-specific API ------------------------------------------------
    def set_items(self, items):
        """Replace the contents and rebuild the rows. Writes back to app data."""
        if isinstance(items, (str, bytes)) or not hasattr(items, "__iter__"):
            raise TypeError(
                f'<List for="{self.attr("for")}"> needs a list, '
                f"got {type(items).__name__}"
            )
        self._items = list(items)
        key = self.attr("for")
        if key in self.app.data:
            self.app.data[key] = self._items
        self._render()

    def items(self):
        return list(self._items)

    def row(self, index):
        """The elements built for one item, as a dict of id -> Element."""
        found = {}
        def walk(element):
            if element.id:
                found[element.id] = element
            for child in element.children:
                walk(child)
        for root in self.rows[index]:
            walk(root)
        return found

    # --- rendering --------------------------------------------------------
    def _render(self):
        for child in self.widget.winfo_children():
            child.destroy()
        for scoped in self._scoped_ids:
            self.app.by_id.pop(scoped, None)
        self._scoped_ids = []
        self.rows = []

        side = tk.LEFT if self.attr("direction") == "horizontal" else tk.TOP
        spacing = _int(self.attr("spacing"), 2)

        if not self._items:
            message = self.attr("empty")
            if message:
                ttk.Label(self.widget, text=message, foreground="grey").pack(
                    side=tk.TOP, anchor="w"
                )
            return

        for index, item in enumerate(self._items):
            built = []
            for template in self.template:
                element = template.clone()
                self._prepare(element, item, index)
                element.build(self.widget).pack(
                    side=side,
                    padx=spacing if side == tk.LEFT else 0,
                    pady=spacing if side == tk.TOP else 0,
                    fill=tk.Y if side == tk.LEFT else tk.X,
                )
                built.append(element)
            self.rows.append(built)

    def _prepare(self, element, item, index):
        """Fill in {placeholders} and tag the element with its row, in place."""
        context = _RowContext(item, index)
        element.attrs = {k: _fill(v, context) for k, v in element.attrs.items()}
        element.text = _fill(element.text, context)
        element.app = self.app
        element.row_item = item
        element.row_index = index

        if element.id:
            # Ids repeat once per row, so they are scoped: "guests[0].name".
            scoped = f"{self.id}[{index}].{element.id}" if self.id else f"{element.id}[{index}]"
            self.app.by_id[scoped] = element
            self._scoped_ids.append(scoped)

        for child in element.children:
            self._prepare(child, item, index)

    # --- value protocol ---------------------------------------------------
    def get_value(self):
        """The list of items currently rendered."""
        return list(self._items)

    def set_value(self, value):
        self.set_items(value)


class Screen(Element):
    """A named group of elements that can be shown or hidden as a unit.

        <App>
          <Text>Always visible, outside any screen</Text>
          <Screen name="Main">   ... </Screen>
          <Screen name="About">  ... </Screen>
        </App>

    Screens start hidden. Call app.show_screen("Main") to reveal one, which
    hides whichever screen was showing. Elements outside a <Screen> are never
    hidden, so they make a good home for a title bar or navigation.

    Hiding works by unpacking the screen's contents from a wrapper frame that
    stays packed. That keeps each screen in its original place in the layout -
    forgetting the screen itself would re-append it at the bottom when shown.
    """

    def build(self, parent):
        if not self.name:
            raise KeyError('<Screen> needs a name="..."')
        for child in self.children:
            if isinstance(child, Screen):
                raise ValueError(
                    f'<Screen name="{self.name}"> contains another <Screen>; '
                    f"screens cannot be nested"
                )

        self.outer = ttk.Frame(parent)
        self.inner = ttk.Frame(self.outer, padding=_int(self.attr("padding"), 0))
        background = self.colors(foreground=None)
        self.style_with(self.outer, "TFrame", background)
        self.style_with(self.inner, "TFrame", background)

        side = tk.LEFT if self.attr("direction") == "horizontal" else tk.TOP
        spacing = _int(self.attr("spacing"), 4)
        fill = tk.Y if side == tk.LEFT else tk.X
        for child in self.children:
            child.build(self.inner).pack(
                side=side,
                padx=spacing if side == tk.LEFT else 0,
                pady=spacing if side == tk.TOP else 0,
                fill=tk.BOTH if _bool(child.attr("expand")) else fill,
                expand=_bool(child.attr("expand")),
            )

        self.visible = False
        self.widget = self.outer
        return self.outer

    @property
    def name(self):
        return self.attr("name")

    def show(self):
        self.inner.pack(fill=tk.BOTH, expand=True)
        # Only claim leftover space while we are the screen on display.
        self.outer.pack_configure(fill=tk.BOTH, expand=True)
        self.visible = True

    def hide(self):
        self.inner.pack_forget()
        self.outer.pack_configure(expand=False)
        self.visible = False

    def get_value(self):
        """True when this screen is the one on display."""
        return self.visible


# ---------------------------------------------------------------------------
# The tag -> class table the parser uses.
# ---------------------------------------------------------------------------

ELEMENTS = {
    "VerticalStack": VerticalStack,
    "HorizontalStack": HorizontalStack,
    "Text": Text,
    "Button": Button,
    "TextField": TextField,
    "CheckBox": CheckBox,
    "Image": Image,
    "List": List,
    "Screen": Screen,
}
