import tkinter as tk
from tkinter import ttk

from minui.elements import Element, ELEMENTS, Text, Screen, _bool, _int


# PATCH: Added Gap Element ('\n')
class Gap(Element):
    def build(self, parent):
        self.var = tk.StringVar(value='\n')
        label = ttk.Label(
            parent,
            textvariable=self.var,
            wraplength=_int(self.attr("width"), 0) or 0,
        )
        self.style_with(label, "TLabel", self.colors())
        size = _int(self.attr("size"))
        if size:
            label.configure(font=("TkDefaultFont", size or 12, "normal"))
        self.widget = label
        return label


# PATCH: Added support for italics
def _build_text(self, parent):
    self.var = tk.StringVar(value=self.attr("value", self.text))
    label = ttk.Label(
        parent,
        textvariable=self.var,
        wraplength=_int(self.attr("width"), 0) or 0,
    )
    self.style_with(label, "TLabel", self.colors())
    size = _int(self.attr("size"))
    if size or _bool(self.attr("bold")) or _bool(self.attr("italic")):
        label.configure(
            font=("TkDefaultFont", size or 12,
                  "bold" if _bool(self.attr("bold")) else "italic" if _bool(self.attr("italic")) else "normal")
        )
    self.widget = label
    return label

# FIX: Screen layout still exists even when hidden
def _show_screen(self):
    self.outer.configure(width=0, height=0)
    self.inner.pack(fill=tk.BOTH, expand=True)
    self.outer.pack_configure(fill=tk.BOTH, expand=True)
    self.visible = True

# FIX: Screen layout still exists even when hidden
def _hide_screen(self):
    self.inner.pack_forget()
    self.outer.configure(width=1, height=1)
    self.outer.pack_configure(fill=tk.NONE, expand=False)
    self.visible = False

def apply_minui_patches():
    ELEMENTS.update({
        "Gap": Gap
    })
    Text.build = _build_text
    Screen.show = _show_screen
    Screen.hide = _hide_screen
