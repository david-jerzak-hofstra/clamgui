"""minui - a tiny XML-markup GUI framework for teaching, built on tkinter.

    <App title="Hello">
      <VerticalStack>
        <Text>What is your name?</Text>
        <TextField id="name"/>
        <Button on_click="greet">Greet</Button>
      </VerticalStack>
    </App>

Three pieces, each small enough to read in one sitting:

    parser.py    markup string -> tree of Element objects
    elements.py  one class per tag; each builds a tkinter widget
    app.py       holds the tree, the window, and your handler functions
"""

from .app import App
from .parser import MarkupError, parse, parse_file
from .elements import (
    ELEMENTS, Element,
    VerticalStack, HorizontalStack,
    Text, Button, TextField, CheckBox, Image, List, Screen, Scroll, If,
)

from . import testing          # import minui.testing in your tests

__all__ = [
    "App", "parse", "parse_file", "MarkupError",
    "Element", "ELEMENTS", "testing",
    "VerticalStack", "HorizontalStack",
    "Text", "Button", "TextField", "CheckBox", "Image", "List", "Screen", "Scroll", "If",
]
__version__ = "3.0.0"
