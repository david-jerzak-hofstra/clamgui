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
from tkinter import font as tkfont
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

# Attributes renamed in v3.0. The old spellings are refused with a message
# rather than ignored, because an ignored handler is a button that silently
# does nothing - the hardest kind of mistake to find.
RENAMED_IN_V3 = {
    "onClick": "on_click",
    "onChange": "on_change",
    "onSelect": "on_select",
}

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


def _gradient_stops(element_name, spec, widget):
    """Parse "#112233, #445566" into validated color stops."""
    stops = [part.strip() for part in spec.split(",") if part.strip()]
    if len(stops) < 2:
        raise ValueError(
            f'{element_name} background_gradient="{spec}" needs at least two '
            f'colors separated by commas, e.g. "#1e1e2e, #3a3a5c"'
        )
    for stop in stops:
        try:
            widget.winfo_rgb(stop)
        except tk.TclError:
            raise ValueError(
                f'{element_name} background_gradient has "{stop}", which is not '
                f"a color Tk understands"
            ) from None
    return stops


def _mix(widget, stops, position):
    """The gradient color at `position` (0.0 -> first stop, 1.0 -> last)."""
    position = min(max(position, 0.0), 1.0)
    segments = len(stops) - 1
    scaled = position * segments
    index = min(int(scaled), segments - 1)
    local = scaled - index

    start = widget.winfo_rgb(stops[index])
    end = widget.winfo_rgb(stops[index + 1])
    # winfo_rgb gives 16-bit channels; Tk color strings want 8-bit.
    channels = (
        int((a + (b - a) * local) / 256) for a, b in zip(start, end)
    )
    return "#%02x%02x%02x" % tuple(min(c, 255) for c in channels)


# Widgets we repaint to match the gradient behind them. Buttons and entries
# are left alone: they are meant to stand out, not blend in.
_BLENDABLE = ("TLabel", "TCheckbutton", "TFrame")


def attach_gradient(frame, spec, horizontal, elements, owner="element"):
    """Draw a gradient behind `frame`'s contents and blend labels into it.

    Tk has no transparency: every widget paints its own opaque background. So
    the gradient goes on a Canvas placed behind everything, and any descendant
    that did not ask for a specific background_color is repainted with the
    gradient color at its own position. That is an approximation of
    transparency, and it is what makes text sit on a gradient convincingly.
    """
    stops = _gradient_stops(owner, spec, frame)
    canvas = tk.Canvas(frame, highlightthickness=0, borderwidth=0)
    canvas.place(x=0, y=0, relwidth=1, relheight=1)
    # Canvas.lower() lowers a canvas *item*; this lowers the widget itself,
    # putting the gradient behind the packed content.
    tk.Misc.lower(canvas)

    # Blending repaints widgets, which fires <Configure> again. Without these
    # two guards that loop never ends and Tk eventually dies, so: never run
    # re-entrantly, and do nothing unless the size actually changed.
    state = {"size": None, "drawing": False, "blend_pending": False}

    def schedule_blend():
        if state["blend_pending"]:
            return
        state["blend_pending"] = True

        def run():
            state["blend_pending"] = False
            if not frame.winfo_exists():
                return
            # Make sure pending layout is done: we are about to read every
            # child's position, and an unlaid-out widget reports the wrong one.
            frame.update_idletasks()
            if frame.winfo_exists():
                _blend(frame, stops, horizontal, elements)

        canvas.after_idle(run)

    def redraw(_event=None):
        if state["drawing"]:
            return
        width, height = canvas.winfo_width(), canvas.winfo_height()
        span = width if horizontal else height
        if span < 2 or (width, height) == state["size"]:
            return

        state["drawing"] = True
        try:
            canvas.delete("gradient")
            for step in range(span):
                color = _mix(canvas, stops, step / (span - 1))
                if horizontal:
                    canvas.create_line(step, 0, step, height, fill=color, tags="gradient")
                else:
                    canvas.create_line(0, step, width, step, fill=color, tags="gradient")
            state["size"] = (width, height)
        finally:
            state["drawing"] = False
        # Blend once the layout has settled: during this handler the children
        # may not have been positioned yet, and we need their real positions.
        schedule_blend()

    # Bind on the canvas, not the frame: the canvas is sized by the placer a
    # moment after the frame resizes, so a frame-level handler would still see
    # a 1x1 canvas and draw nothing. after_idle covers the very first layout.
    canvas.bind("<Configure>", redraw, add="+")
    # Children moving (a screen switch, a list rebuild) changes what sits
    # where, so re-blend when the container itself is reconfigured too.
    frame.bind("<Configure>", lambda _e: schedule_blend(), add="+")
    canvas.after_idle(redraw)
    return canvas


def _blend(host, stops, horizontal, elements):
    """Repaint descendants to match the gradient where they sit."""
    for element in elements:
        widget = element.widget
        if widget is None or not widget.winfo_exists():
            continue
        if not element.attr("background_color") and widget.winfo_class() in _BLENDABLE:
            if horizontal:
                offset = (widget.winfo_rootx() + widget.winfo_width() / 2) - host.winfo_rootx()
                span = host.winfo_width()
            else:
                offset = (widget.winfo_rooty() + widget.winfo_height() / 2) - host.winfo_rooty()
                span = host.winfo_height()
            color = _mix(host, stops, offset / max(span - 1, 1))

            # One style per element, reconfigured in place: making a new style
            # on every redraw would leak a style per resize event.
            if element._blend_style is None:
                element._blend_style = f"minuiBlend{next(_style_ids)}.{widget.winfo_class()}"
            ttk.Style(master=widget).configure(element._blend_style, background=color)
            widget.configure(style=element._blend_style)
        _blend(host, stops, horizontal, element.children)


class Element:
    """Base class for everything that can appear in the markup."""

    # True when children are a template to be stamped out per item (<List>)
    # rather than widgets built once. The App skips them when indexing ids.
    TEMPLATE_CHILDREN = False

    # Attributes this component renamed, old -> new. The parser refuses the
    # old spelling rather than ignoring it. See RENAMED_IN_V3 for the ones
    # that apply to every component.
    RENAMED = {}

    def __init__(self, attrs, text="", children=None):
        self.attrs = attrs
        self.text = text
        self.children = children or []
        self.app = None        # set by the App when the tree is built
        self.widget = None     # the tkinter widget, once build() has run
        self.row_item = NO_ROW # the <List> item this element was rendered for
        self.row_index = None
        self._blend_style = None   # style used to blend into a gradient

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
        # Always bind the Style to this widget: ttk.Style() with no master
        # falls back to tkinter's default root, which can be a destroyed one.
        ttk.Style(master=widget).configure(name, **options)
        widget.configure(style=name)
        return widget

    def attach_gradient_if_asked(self, frame):
        """Give `frame` a gradient background when this element asks for one."""
        spec = self.attr("background_gradient")
        if not spec:
            return None
        return attach_gradient(
            frame,
            spec,
            self.attr("gradient_direction") == "horizontal",
            self.children,
            owner=type(self).__name__,
        )

    def handler(self, name):
        """Look up an `on_click="save"` style attribute in the app's handlers."""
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
        self.attach_gradient_if_asked(frame)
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
    """<Text>hello</Text> - a static label.

    wrap="420" wraps the text at that many pixels. It was called width before
    v3.0, which clashed with <TextField width="24">, counted in characters.
    """

    RENAMED = {"width": "wrap"}

    def build(self, parent):
        self.var = tk.StringVar(master=parent, value=self.attr("value", self.text))
        label = ttk.Label(
            parent,
            textvariable=self.var,
            wraplength=_int(self.attr("wrap"), 0) or 0,
        )
        self.style_with(label, "TLabel", self.colors())

        size = _int(self.attr("size"))
        bold = _bool(self.attr("bold"))
        if size or bold:
            # Start from the platform's own default font and change only what
            # was asked for. Writing ("TkDefaultFont", size, "bold") instead
            # would be wrong: the first item of a font tuple is a font FAMILY,
            # and "TkDefaultFont" is the name of a font, not a family - so Tk
            # falls back to whatever family it likes, differently per platform.
            # Copying also leaves the real TkDefaultFont alone; configuring it
            # would restyle every default-font widget in the app.
            font = tkfont.nametofont("TkDefaultFont", root=label).copy()
            if size:
                font.configure(size=size)
            if bold:
                font.configure(weight="bold")
            self._font = font          # the widget keeps only a name; hold the object
            label.configure(font=font)
        self.widget = label
        return label

    def get_value(self):
        return self.var.get()

    def set_value(self, value):
        self.var.set(str(value))


class Button(Element):
    """<Button on_click="save">Save</Button>"""

    def build(self, parent):
        on_click = self.handler("on_click")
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
        self.var = tk.StringVar(master=parent, value=self.attr("value", ""))
        entry = ttk.Entry(
            parent,
            textvariable=self.var,
            width=_int(self.attr("width"), 24),
            show="*" if _bool(self.attr("password")) else "",
        )

        # An Entry's background option is called "fieldbackground".
        self.style_with(entry, "TEntry", self.colors(background="fieldbackground"))
        self.widget = entry
        # The placeholder greys the text out, so remember what to restore.
        self._text_color = self.attr("foreground_color") or "black"

        # Whether the grey placeholder is what is currently on screen. This is
        # a flag rather than a comparison against the text, so that someone who
        # types the placeholder wording verbatim still reads back as that text
        # instead of as an empty field.
        self._placeholder = self.attr("placeholder") or None
        self._showing_placeholder = False
        if self._placeholder and not self.var.get():
            self._show_placeholder()
        if self._placeholder:
            entry.bind("<FocusIn>", lambda _e: self._clear_placeholder())
            entry.bind("<FocusOut>", lambda _e: self._restore_placeholder())

        on_change = self.handler("on_change")
        if on_change:
            self.var.trace_add("write", lambda *_: self.invoke(on_change))

        return entry

    # --- placeholder plumbing ---------------------------------------------
    def _show_placeholder(self):
        # The flag is set first: writing the variable fires on_change, and the
        # handler must already see this as an empty field.
        self._showing_placeholder = True
        self.var.set(self._placeholder)
        self.widget.configure(foreground="grey")

    def _clear_placeholder(self):
        if self._showing_placeholder:
            self._showing_placeholder = False
            self.var.set("")
            self.widget.configure(foreground=self._text_color)

    def _restore_placeholder(self):
        if self._placeholder and not self.var.get():
            self._show_placeholder()

    def _has_focus(self):
        try:
            return self.widget.focus_get() is self.widget
        except Exception:
            return False

    # --- value protocol ---------------------------------------------------
    def get_value(self):
        return "" if self._showing_placeholder else self.var.get()

    def set_value(self, value):
        text = str(value)
        if not text and self._placeholder and not self._has_focus():
            self._show_placeholder()
            return
        self._showing_placeholder = False
        self.var.set(text)
        self.widget.configure(foreground=self._text_color)


class CheckBox(Element):
    """<CheckBox id="agree" value="true">I agree</CheckBox>

    value="true" starts it ticked. It was called checked before v3.0; value
    is what <Text> and <TextField> already used, and what app.get()/app.set()
    read and write.
    """

    RENAMED = {"checked": "value"}

    def build(self, parent):
        self.var = tk.BooleanVar(master=parent, value=_bool(self.attr("value")))
        on_change = self.handler("on_change")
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
            <Button on_click="remove_guest">Remove</Button>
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
        # An <If> may be watching this list; it cannot see the change itself.
        if self.app.conditionals:
            self.app.refresh()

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


class _Collapsible:
    """Show/hide helper shared by <Screen> and <If>.

    Hiding has to remove the wrapper frame from the layout entirely, otherwise
    an empty frame (and its parent's padding around it) still takes up room.
    So we remember the pack options and the sibling we sat before, and restore
    both on show - which is what keeps a screen in its original position
    instead of being re-appended at the bottom.
    """

    def _capture_place(self):
        """Record where we sit. Only valid while we are packed."""
        if getattr(self, "_pack_options", None) is not None:
            return
        info = dict(self.outer.pack_info())
        info.pop("in", None)
        self._pack_options = info
        self._siblings = list(self.outer.master.pack_slaves())

    def _next_packed_sibling(self):
        """The first sibling after us that is currently on screen, if any."""
        try:
            position = self._siblings.index(self.outer)
        except ValueError:
            return None
        for sibling in self._siblings[position + 1:]:
            if sibling.winfo_exists() and sibling.winfo_manager() == "pack":
                return sibling
        return None

    def show(self):
        self._capture_place()
        self.inner.pack(fill=tk.BOTH, expand=True)
        if not self.outer.winfo_manager():
            before = self._next_packed_sibling()
            options = dict(self._pack_options)
            if before is not None:
                options["before"] = before
            self.outer.pack(**options)
        self.visible = True

    def hide(self):
        self._capture_place()
        self.inner.pack_forget()
        self.outer.pack_forget()      # leave the layout completely
        self.visible = False


class Screen(_Collapsible, Element):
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
        self.attach_gradient_if_asked(self.inner)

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
        self._pack_options = None
        self.widget = self.outer
        return self.outer

    @property
    def name(self):
        return self.attr("name")

    def get_value(self):
        """True when this screen is the one on display."""
        return self.visible


class Scroll(Element):
    """Makes the elements nested inside it scrollable.

        <Scroll height="200">
          <VerticalStack> ...lots of content... </VerticalStack>
        </Scroll>

    tkinter cannot scroll an ordinary frame, so this is the standard recipe:
    a Canvas that *can* scroll, holding a frame that holds your elements. The
    frame's size drives the canvas's scrollregion, and the canvas's width is
    pushed back onto the frame so content fills the width instead of being
    clipped to its natural size.

    Vertical only - that covers the usual case and keeps the recipe readable.
    """

    def build(self, parent):
        frame = ttk.Frame(parent)
        background = self.colors(foreground=None)

        self.canvas = tk.Canvas(
            frame,
            height=_int(self.attr("height"), 200),
            highlightthickness=0,          # no focus ring around the viewport
            borderwidth=0,
        )
        if "background" in background:
            self.canvas.configure(background=background["background"])

        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.inner = ttk.Frame(self.canvas, padding=_int(self.attr("padding"), 0))
        self.style_with(self.inner, "TFrame", background)
        window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")

        spacing = _int(self.attr("spacing"), 4)
        for child in self.children:
            child.build(self.inner).pack(
                side=tk.TOP,
                pady=spacing,
                fill=tk.BOTH if _bool(child.attr("expand")) else tk.X,
                expand=_bool(child.attr("expand")),
            )

        # Content grew or shrank -> tell the canvas how far it may scroll.
        self.inner.bind(
            "<Configure>",
            lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        # Viewport resized -> make the content match its width.
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(window, width=e.width),
        )

        # Wheel scrolling, bound only while the pointer is over this canvas so
        # two Scrolls on one screen do not fight over the wheel.
        self.canvas.bind("<Enter>", lambda _e: self.canvas.bind_all("<MouseWheel>", self._on_wheel))
        self.canvas.bind("<Leave>", lambda _e: self.canvas.unbind_all("<MouseWheel>"))
        # The wheel binding is global, so drop it when this canvas goes away.
        self.canvas.bind("<Destroy>", lambda _e: self.canvas.unbind_all("<MouseWheel>"))

        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.widget = frame
        return frame

    def _on_wheel(self, event):
        # Windows reports deltas in multiples of 120; macOS reports small ints.
        step = -event.delta
        if abs(event.delta) >= 120:
            step = int(step / 120)
        self.canvas.yview_scroll(step, "units")

    def scroll_to_top(self):
        self.canvas.yview_moveto(0)

    def scroll_to_bottom(self):
        self.canvas.yview_moveto(1)


class If(_Collapsible, Element):
    """Shows or hides what is nested inside it, based on another value.

        <CheckBox id="vip">VIP guest</CheckBox>
        <If value="vip">
          <Text>Only VIPs see this.</Text>
        </If>

    `value` names either an element id or a key in the App's `data`. The
    content shows when that value is truthy; add invert="true" to flip it.

    When `value` names a control that holds a tk variable (a TextField or a
    CheckBox), the If re-checks itself automatically as that control changes.
    Otherwise call app.refresh() after changing the underlying data.
    """

    def build(self, parent):
        if not self.attr("value"):
            raise KeyError('<If> needs a value="..." naming an element id or a data key')

        self.outer = ttk.Frame(parent)
        self.inner = ttk.Frame(self.outer, padding=_int(self.attr("padding"), 0))
        background = self.colors(foreground=None)
        self.style_with(self.outer, "TFrame", background)
        self.style_with(self.inner, "TFrame", background)

        spacing = _int(self.attr("spacing"), 4)
        for child in self.children:
            child.build(self.inner).pack(
                side=tk.TOP,
                pady=spacing,
                fill=tk.BOTH if _bool(child.attr("expand")) else tk.X,
                expand=_bool(child.attr("expand")),
            )

        self.visible = False
        self._pack_options = None
        self.widget = self.outer
        # The App refreshes every <If> once the whole tree is built, because
        # the value we depend on may belong to an element built after us.
        self.app.conditionals.append(self)
        return self.outer

    def bind_source(self):
        """Follow the source control's variable, when it has one."""
        source = self.app.by_id.get(self.attr("value"))
        variable = getattr(source, "var", None)
        if variable is not None:
            variable.trace_add("write", lambda *_: self.refresh())

    def current_value(self):
        name = self.attr("value")
        if name in self.app.by_id:
            return self.app.by_id[name].get_value()
        if name in self.app.data:
            return self.app.data[name]
        ids = ", ".join(sorted(self.app.by_id)) or "(none)"
        keys = ", ".join(sorted(self.app.data)) or "(none)"
        raise KeyError(
            f'<If value="{name}"> matches no element id and no data key; '
            f"ids: {ids}; data keys: {keys}"
        )

    def refresh(self):
        """Re-check the value and show or hide accordingly."""
        # Tk writes to variables while tearing a window down, which would run
        # this against widgets that no longer exist.
        try:
            if not self.outer.winfo_exists():
                return
        except tk.TclError:
            return
        showing = bool(self.current_value())
        if _bool(self.attr("invert")):
            showing = not showing
        self.show() if showing else self.hide()

    def get_value(self):
        """True when the content is on display."""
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
    "Scroll": Scroll,
    "If": If,
}
