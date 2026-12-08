from minui.elements import Screen
import tkinter.constants


def _show_screen(self):
    self.outer.configure(width=0, height=0)
    self.inner.pack(fill=tkinter.BOTH, expand=True)
    self.outer.pack_configure(fill=tkinter.BOTH, expand=True)
    self.visible = True

def _hide_screen(self):
    self.inner.pack_forget()
    self.outer.configure(width=1, height=1)
    self.outer.pack_configure(fill=tkinter.NONE, expand=False)
    self.visible = False

def run_minui_fixes():
    Screen.show = _show_screen
    Screen.hide = _hide_screen
