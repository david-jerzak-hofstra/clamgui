"""minui - a tiny XML-markup GUI framework for teaching, built on tkinter.

    <App title="Hello">
      <VerticalStack>
        <Text>What is your name?</Text>
        <TextField id="name"/>
        <Button onClick="greet">Greet</Button>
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
    Text, Button, TextField, CheckBox, Image, List, Screen,
)

__all__ = [
    "App", "parse", "parse_file", "MarkupError",
    "Element", "ELEMENTS",
    "VerticalStack", "HorizontalStack",
    "Text", "Button", "TextField", "CheckBox", "Image", "List", "Screen",
]
__version__ = "0.1.0"
