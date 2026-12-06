# minui

A tiny XML-markup GUI framework for Python, built on tkinter. Written to be read:
about 400 lines across three files, no dependencies beyond the standard library.

```xml
<App title="Hello" width="320">
  <VerticalStack>
    <Text>What is your name?</Text>
    <TextField id="name" placeholder="Ada"/>
    <Button onClick="greet">Greet</Button>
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
| `<Text>` | a label | `value`, `size`, `bold`, `width` |
| `<Button>` | a button | `label`, `onClick`, `disabled` |
| `<TextField>` | one-line input | `value`, `placeholder`, `width`, `password`, `onChange` |
| `<CheckBox>` | a tick box | `label`, `checked`, `onChange` |
| `<Image>` | a picture | `src`, `width`, `height` |
| `<List>` | repeats its nested children per list item | `for`, `spacing`, `empty`, `direction` |
| `<Screen>` | a named group shown or hidden as a unit | `name`, `spacing`, `padding`, `direction` |

Any element takes `id` (a handle, see below), `expand="true"` (so it grows with
the window), and `foreground_color` / `background_color`. For `Text`, `Button` and `CheckBox` the inner text
is the label, so `<Button>Save</Button>` and `<Button label="Save"/>` are the same.

## `<List for="...">`

`<List>` is a container: it repeats whatever you nest inside it, once per item
in a Python list. `for` names a key in the `data` dict you hand the App.

```xml
<List id="guests" for="guests" spacing="3" empty="No guests yet.">
  <HorizontalStack spacing="8">
    <Text id="label" width="260">{index}. {name} - seat {seat}</Text>
    <CheckBox id="here" onChange="on_arrival">arrived</CheckBox>
    <Button onClick="remove_guest">Remove</Button>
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

`onClick` and `onChange` name a key in the `handlers` dict you pass in. Each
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
fires `onChange`, whose handler reads the field with `app.get("name")` and
rewrites a label with `app.set("greeting", ...)`; the Add button appends to the
`<List>`, and each row the List builds carries its own label, checkbox and
Remove button, each one knowing which guest it belongs to. It also has two
`<Screen>`s with a header and status line outside them, and is coloured
throughout.

## How it works

Three files, one job each:

- `minui/parser.py` — runs the markup through `xml.etree` and maps each tag to a
  class via the `ELEMENTS` table.
- `minui/elements.py` — one class per tag. Each stores its attributes and
  children, and its `build(parent)` creates the real tkinter widget. Input
  widgets also implement `get_value`/`set_value`.
- `minui/app.py` — walks the tree to index `id`s and screens, opens the window,
  builds everything into it, and starts tkinter's event loop.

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

It is a teaching skeleton, so: layout is tkinter's `pack` and nothing more, there
is no reactive re-render (handlers call `app.set` themselves), and no styling
system beyond the handful of attributes above.
