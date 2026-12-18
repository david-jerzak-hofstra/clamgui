import tkinter as tk
from tkinter import ttk

from minui.elements import Element, ELEMENTS, Text, _bool, _int


# PATCH: Added Gap Element ('\n')
class Gap(Element):
    def build(self, parent):
        self.var = tk.StringVar(master=parent, value='\n')
        label = ttk.Label(
            parent,
            textvariable=self.var,
            wraplength=_int(self.attr("wrap"), 0) or 0,
        )
        self.style_with(label, "TLabel", self.colors())

        size = _int(self.attr("size"))
        if size:
            font = tk.font.nametofont("TkDefaultFont", root=label).copy()
            if size:
                font.configure(size=size)
            self._font = font
            label.configure(font=font)
        self.widget = label
        return label


# PATCH: Added ability to change text color in code
def set_text_color(app, id : str, fg : str, bg : str = "#ffffff"):
    label = app.by_id[id].widget
    style = ttk.Style(master=label)
    style.configure("StatusAlert.TLabel", background=bg, foreground=fg)
    label.configure(style="StatusAlert.TLabel")
    app.window.update()


# PATCH: Added support for italics
def _build_text(self, parent):
    self.var = tk.StringVar(master=parent, value=self.attr("value", self.text))
    label = ttk.Label(
        parent,
        textvariable=self.var,
        wraplength=_int(self.attr("wrap"), 0) or 0,
    )
    self.style_with(label, "TLabel", self.colors())

    size = _int(self.attr("size"))
    bold = _bool(self.attr("bold"))
    italic = _bool(self.attr("italic"))
    if size or bold or italic:
        font = tk.font.nametofont("TkDefaultFont", root=label).copy()
        if size:
            font.configure(size=size)
        if bold:
            font.configure(weight="bold")
        if italic:
            font.configure(slant="italic")
        self._font = font
        label.configure(font=font)
    self.widget = label
    return label


def apply_minui_patches():
    ELEMENTS.update({
        "Gap": Gap
    })
    Text.build = _build_text
