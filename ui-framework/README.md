# minui

A tiny XML-markup GUI framework for Python, built on tkinter. Written to be read:
about 400 lines across three files, no dependencies beyond the standard library.

```xml
<App title="Hello" width="320">
  <VerticalStack>
    <Text>What is your name?</Text>
    <TextField id="name" placeholder="Ada"/>
    <Button on_click="greet">Greet</Button>
    <Text id="out"/>
  </VerticalStack>
</App>
```

```python
from minui import App

def greet(app):
    app.set("out", f"Hello, {app.get('name')}!")

App.from_file("ui.xml", handlers={"greet": greet}).run()
```

## New in v3.0

Three unrelated breaking changes. Each old spelling is **refused when the
markup is read**, with a message naming its replacement, so nothing fails
silently - a renamed attribute never becomes a button that quietly stops
working. See [CHANGELOG.txt](CHANGELOG.txt) for the reasoning behind each.

```xml
<Button onClick="save">Save</Button>              <!-- before v3.0 -->
<Button on_click="save">Save</Button>             <!-- now -->

<Text width="420">long text...</Text>             <!-- before v3.0 -->
<Text wrap="420">long text...</Text>              <!-- now -->

<CheckBox checked="true">I agree</CheckBox>       <!-- before v3.0 -->
<CheckBox value="true">I agree</CheckBox>         <!-- now -->
```

1. **Handler attributes are snake_case**: `onClick` -> `on_click` and
   `onChange` -> `on_change`, on `<Button>`, `<TextField>` and `<CheckBox>`.
2. **`<Text width>` is `<Text wrap>`**, because it sets the pixel column the
   text wraps at, and `width` already meant characters on `<TextField>`.
   `<TextField width>` and `<Image width>` are unchanged.
3. **`<CheckBox checked>` is `<CheckBox value>`**, matching `<Text>`,
   `<TextField>`, and what `app.get()` / `app.set()` read and write.

## Running it

```sh
uv run examples/demo.py
```

**Use uv, and Python 3.14.** macOS's system `python3` (3.9) is built against
Tk 8.5.9 from 2010, which opens *blank windows* on current macOS - the widgets
are built and packed, they just never get drawn. uv's Python 3.14 ships Tk 9.0,
which renders correctly; `.python-version` pins it. If you see an empty window,
check what you are on:

```sh
uv run python -c "import tkinter; print(tkinter.TkVersion)"   # want 8.6 or 9.0
```

There is nothing else to install - tkinter comes with Python. `uv sync --extra
images` adds Pillow, which is optional and only buys JPEG support and smooth
image resizing.

## The elements

| Tag | What it does | Attributes |
|---|---|---|
| `<VerticalStack>` | stacks children top to bottom | `spacing`, `padding` |
| `<HorizontalStack>` | stacks children left to right | `spacing`, `padding` |
| `<Text>` | a label | `value`, `size`, `bold`, `wrap` |
| `<Button>` | a button | `label`, `on_click`, `disabled` |
| `<TextField>` | one-line input | `value`, `placeholder`, `width`, `password`, `on_change` |
| `<CheckBox>` | a tick box | `label`, `value`, `on_change` |
| `<Image>` | a picture | `src`, `width`, `height` |
| `<List>` | repeats its nested children per list item | `for`, `spacing`, `empty`, `direction` |
| `<Screen>` | a named group shown or hidden as a unit | `name`, `spacing`, `padding`, `direction` |
| `<Scroll>` | makes the content inside it scrollable | `height`, `spacing`, `padding` |
| `<If>` | shows the content inside while a value is truthy | `value`, `invert` |
| `<Scroll>` | makes the content inside it scrollable | `height`, `spacing`, `padding` |
| `<If>` | shows the content inside while a value is truthy | `value`, `invert`, `spacing` |

Any element takes `id` (a handle, see below), `expand="true"` (so it grows with
the window), and `foreground_color` / `background_color`; containers also take
`background_gradient`. For `Text`, `Button` and `CheckBox` the inner text
is the label, so `<Button>Save</Button>` and `<Button label="Save"/>` are the same.

## `<List for="...">`

`<List>` is a container: it repeats whatever you nest inside it, once per item
in a Python list. `for` names a key in the `data` dict you hand the App.

```xml
<List id="guests" for="guests" spacing="3" empty="No guests yet.">
  <HorizontalStack spacing="8">
    <Text id="label" wrap="260">{index}. {name} - seat {seat}</Text>
    <CheckBox id="here" on_change="on_arrival">arrived</CheckBox>
    <Button on_click="remove_guest">Remove</Button>
  </HorizontalStack>
</List>
```

```python
App.from_file("ui.xml", handlers=..., data={"guests": [
    {"name": "Grace Hopper", "seat": 1},
]}).run()
```

The children are a **template**, cloned for each item, so every row gets its own
widgets - ticking one row's checkbox leaves the others alone. Inside the
template you can nest anything, stacks included, to any depth.

**Placeholders.** Across both text and attributes, `{item}` is the list entry
itself, `{index}` is the row number, and `{field}` is shorthand for
`item["field"]` on a dict or `item.field` on an object. A list of plain strings
just uses `{item}`.

**Row handlers.** A handler named inside the template is called with
`(app, item)` rather than `(app)`, so it knows which row it belongs to:

```python
def remove_guest(app, guest):
    guests = app.element("guests")
    guests.set_items([g for g in guests.items() if g is not guest])
```

**Changing the contents.** Hand the List a new Python list and the rows rebuild:

```python
guests = app.element("guests")
guests.items()                 # current contents
guests.set_items([...])        # rebuild the rows; also writes back to app data
guests.row(0)                  # that row's elements, as a dict of id -> Element
app.get("guests")              # the items currently rendered
```

Ids inside a row repeat, so they are scoped rather than global:
`guests[0].label`. Use `app.element("guests").row(0)["label"]` to reach one, or
the scoped name with `app.get`. `empty="..."` sets the message shown when the
list has no items, and `direction="horizontal"` lays the rows out in a row
instead of a column.

## Screens

`<Screen name="...">` groups elements so they can be shown and hidden together.
Elements outside a screen are never hidden, which makes them the place for a
header or a status line:

```xml
<App>
  <Text>Always visible</Text>
  <Screen name="Guests"> ... </Screen>
  <Screen name="About">  ... </Screen>
</App>
```

**Screens start hidden**, so pick one before handing over to tkinter:

```python
app = App.from_file("ui.xml", handlers=...)
app.show_screen("Guests")      # works before run(); applied once built
app.run()
```

A hidden screen takes up no space at all, and reappears where it was defined.
`app.show_screen(name)` reveals that screen and hides whichever was showing;
`app.current_screen` is the name on display, or `None`. Switching is just
hiding and showing, so a screen keeps its widgets and their state - text typed
on one screen is still there when you come back.

Screens cannot be nested, names must be unique, and asking for a screen that
does not exist raises an error listing the ones that do.

## Colors

Every visible element takes `foreground_color` (text) and `background_color`,
as a Tk color name or hex value:

```xml
<Button foreground_color="#1e1e2e" background_color="tomato">Remove</Button>
```

Colors do **not** inherit: putting a background on a stack does not tint the
labels inside it, so set it on both if you want a solid block. Each coloured
element gets its own ttk style, so one red button does not repaint the rest.
An unknown color is an error at build time, naming the element and attribute.

`<App>` additionally takes `background_color` for the window itself, and
`theme`, which matters on macOS: the default `aqua` theme draws native buttons
and entries itself and **ignores `background_color` on them**. Set
`theme="clam"` (as the demo does) for colors to apply everywhere.

## Gradients

`background_gradient` takes two or more comma-separated colors and paints a
gradient behind a container's content. It works on `<App>`, `<Screen>`,
`<VerticalStack>` and `<HorizontalStack>`:

```xml
<Screen name="About" background_gradient="#1e1e2e, #4a3a6a">
  <Text foreground_color="#f5f5ff">Sitting on a gradient</Text>
</Screen>
```

`gradient_direction="horizontal"` runs it left to right instead of top to
bottom, and more than two stops are fine: `"red, yellow, green"`.

**How it works, and the catch.** Tk widgets are never transparent - every one
paints its own opaque background - so a gradient alone would be hidden behind
solid rectangles wherever a label sits. The gradient therefore goes on a
canvas behind the content, and any label, checkbox or nested stack that has
**no** `background_color` of its own is repainted to match the gradient color
at its own position. That approximation is what lets text sit on a gradient
convincingly.

Two consequences worth knowing:

- Setting `background_color` on a child opts it out of blending, and it will
  show as a solid rectangle on top of the gradient. Leave it off for anything
  that should blend in.
- Buttons and text fields are deliberately never blended: they are meant to
  stand out. On macOS's `aqua` theme they would ignore it anyway (see Colors).

`<Scroll>` does not take a gradient: its content sits on an opaque scrolling
frame, so use a solid `background_color` there.

## `<Scroll>` and `<If>`

`<Scroll>` makes whatever is nested inside it scrollable, which is how you fit
a long list into a fixed window:

```xml
<Scroll height="170">
  <List id="guests" for="guests"> ... </List>
</Scroll>
```

`height` is the height of the visible area in pixels. The wheel scrolls it
while the pointer is over it, and `scroll_to_top()` / `scroll_to_bottom()` on
the element move it from code. It scrolls vertically only - enough for the
usual case, and it keeps the recipe (a Canvas holding a frame) readable.

`<If>` shows or hides what is nested inside it, based on another value:

```xml
<CheckBox id="vip">VIP guest</CheckBox>
<If value="vip">
  <Text>VIPs are marked with a star.</Text>
</If>
```

`value` names either an element id or a key in `data`; the content shows while
that value is truthy, and `invert="true"` flips it. When `value` names a
TextField or a CheckBox, the `<If>` follows it automatically - no handler
needed. For anything it cannot watch, such as a list in `data`, call
`app.refresh()` after changing it (a `<List>` does this for you).

Hiding - for both `<If>` and `<Screen>` - takes the content out of the layout
entirely, so it costs no space, and shows it again in its original position
rather than appending it at the bottom.

An `<If>` whose `value` matches no element id and no data key is an error
naming both sets, rather than quietly showing nothing.

Inside a `<List>` row, `<If value="...">` sees global ids and data keys, not
that row's own scoped ids.

## Fonts and platforms

`<Text size="16" bold="true">` starts from the platform's own default font and
changes only the size or weight asked for, so bold looks right on macOS,
Windows and Linux alike, and `bold` on its own does not also change the size.

If you add font handling elsewhere, do not write `font=("TkDefaultFont", 12,
"bold")`. The first item of a font tuple is a font *family*, and
`TkDefaultFont` is the name of a font, not a family - Tk then falls back to
whatever family it chooses, which differs per platform. Copy the named font
instead:

```python
from tkinter import font as tkfont

font = tkfont.nametofont("TkDefaultFont", root=widget).copy()
font.configure(weight="bold")
```

Copying matters: configuring `TkDefaultFont` itself would restyle every
default-font widget in the app.

## The `id` attribute

`id` is the name a handler uses to reach a widget. It does nothing visual. When
the window is built, the App walks the element tree and indexes every element
that has one into `app.by_id`; that index is what `app.get`, `app.set` and
`app.element` look in. Elements without an `id` are still drawn - they just
cannot be addressed later, which is fine for static labels and spacing stacks.

```xml
<TextField id="name"/>         <!-- addressable -->
<Text>Static caption</Text>    <!-- drawn, but no handle -->
```

```python
app.get("name")        # read its value
app.set("name", "Ada") # write its value
app.element("name")    # the Element, whose .widget is the raw tkinter widget
app.values()           # every addressable element's value, as a dict
```

Ids must be unique, and a duplicate is an error at build time rather than a
silent overwrite. Asking for an id that does not exist raises an error listing
the ids that do. Inside a `<List>` the same id repeats once per row, so there it
is scoped to `listid[row].id` - see above.

## Handlers

`on_click` and `on_change` name a key in the `handlers` dict you pass in. Each
handler is called with the app, which is how it reaches the widgets:

```python
app.get("name")          # that field's current value
app.set("out", "hi")     # change a widget's value
app.values()             # every id'd widget's value, as a dict
app.element("name")      # the Element, whose .widget is the raw tkinter widget
```

A handler named in the markup but missing from the dict raises an error naming
the handler, as does an unknown tag or a duplicate `id` — mistakes in the markup
should say what is wrong rather than fail silently.

The demo in `examples/` is built around this cycle: typing in the name field
fires `on_change`, whose handler reads the field with `app.get("name")` and
rewrites a label with `app.set("greeting", ...)`; the Add button appends to the
`<List>`, and each row the List builds carries its own label, checkbox and
Remove button, each one knowing which guest it belongs to. It also has two
`<Screen>`s with a header and status line outside them, and is coloured
throughout.

## Testing by driving the UI

`examples/test_demo.py` is a worked example: it opens the real demo and drives
it the way a person would, so each check covers the markup and the handlers
together. Rename an id or wire a button to the wrong handler, and it fails.

The test does not restate any of the app. `demo.py` exposes a factory, and both
the app and its tests go through it:

```python
# demo.py
def create_app(guests=None):
    """`guests` replaces the starting list; it is copied, so the app can add
    and remove guests without editing what it was handed."""
    ...

if __name__ == "__main__":
    create_app().run()
```

```python
# test_demo.py
from demo import create_app
from minui.testing import launch

app = launch(create_app(guests=[{"name": "Grace Hopper", "seat": 1}]))
```

Same markup, same handlers, a starting list the test chooses. That is worth
copying into your own apps: keep a `create_app(...)` that takes whatever the
app would otherwise hard-code, and let `__main__` be one line.

```sh
uv run examples/test_demo.py              # watch it, ~0.4s per step (~15s total)
uv run examples/test_demo.py --delay 1    # slower still
uv run examples/test_demo.py --fast       # no pauses, for CI
```

**The pauses are on by default**, so a student can watch the window and see each
click and keystroke land - text is even typed a character at a time. While a
delay is set, each action also prints what it did, so the console and the
window tell the same story:

```
  test_adding_a_guest_adds_a_row
       . type "Katherine Johnson" into "name"
       . click "add"
  ok   test_adding_a_guest_adds_a_row
```

In your own tests, `minui.testing.set_delay(seconds)` changes the pace and
`set_delay(0)` turns it off; `MINUI_TEST_DELAY` does the same from the
environment. The pause keeps pumping events rather than sleeping through them,
so the window stays responsive and visibly repaints while you watch.

```python
from minui.testing import click, set_text, check, visible, text_of, rows_of

set_text(app, "name", "Katherine Johnson")   # types, firing on_change
click(app, "add")                            # presses the real Button
assert rows_of(app, "guests") == 3
assert text_of(app, "guests[2].label") == "2. Katherine Johnson - seat 3"

check(app, "vip", True)                      # ticks a CheckBox
assert visible(app, "vip_note")              # an <If> revealed its content
```

A whole test file is the setup, the checks, and one line to run them:

```python
def start():
    return launch(create_app(guests=[...]))

def test_adding_a_guest(app):
    set_text(app, "name", "Ada Lovelace")
    click(app, "add")
    assert rows_of(app, "guests") == 3

if __name__ == "__main__":
    sys.exit(run_tests(setup=start))
```

`run_tests` finds every `test_*` function in the file, in the order they are
written, runs each against the app that `setup` returns, prints a summary and
returns an exit code. It also handles `--delay` and `--fast`, so there is no
argument parsing to write. A test that fails an assertion and one that breaks
outright are both reported, and the rest still run.

`launch(app)` is `build()` plus a first settle - the only one a test needs,
because every helper below settles the window after it acts.

`minui/testing.py` holds the helpers: `launch`, `click`, `click_in_row`,
`set_text`, `toggle`, `check`, `text_of`, `visible`, `rows_of`, `row`,
`scroll_to_top`, `scroll_to_bottom`, `scroll_position`, `set_delay`, `delay`
and `run_tests`. (`pump` is there too, for the rare case where you drive a
widget directly and need the window to catch up.) They go
through the real widgets - `click` runs the same command tkinter runs on a real
press - rather than calling your handler functions directly.

`visible()` walks the packing chain instead of asking tkinter whether pixels
are on screen, so it stays correct for a window that is behind another or not
yet drawn.

A window does open while the tests run: tkinter needs a real one to lay widgets
out. Nothing types into it, and it closes itself at the end.

## How it works

Three files, one job each:

- `minui/parser.py` — runs the markup through `xml.etree` and maps each tag to a
  class via the `ELEMENTS` table.
- `minui/elements.py` — one class per tag. Each stores its attributes and
  children, and its `build(parent)` creates the real tkinter widget. Input
  widgets also implement `get_value`/`set_value`.
- `minui/app.py` — walks the tree to index `id`s and screens, opens the window,
  builds everything into it, and starts tkinter's event loop.
- `minui/testing.py` — helpers for driving an app from a test.

## Adding an element

Write a class with a `build`, then register it — that is the whole extension story:

```python
# in minui/elements.py
class Slider(Element):
    def build(self, parent):
        self.var = tk.DoubleVar(value=float(self.attr("value", 0)))
        self.widget = ttk.Scale(parent, variable=self.var,
                                from_=float(self.attr("min", 0)),
                                to=float(self.attr("max", 100)))
        return self.widget

    def get_value(self):
        return self.var.get()

    def set_value(self, value):
        self.var.set(float(value))

ELEMENTS["Slider"] = Slider
```

## Deliberate limits

It is a teaching skeleton, so: layout is tkinter's `pack` and nothing more,
there is no general reactive re-render (`<If>` follows a single control, but
otherwise handlers call `app.set` themselves), `<Scroll>` is vertical only, and
there is no styling system beyond the attributes above.


# TODO:

- Bug report: Bolding don't work?
- Feature: Gradient?