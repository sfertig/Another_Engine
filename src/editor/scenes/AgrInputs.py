import pygame
import ast
from PyScene import Vector2D

from ...Net import Net
from ...utils import *


class Input:
    def __init__(self, sub, _type: str, value: str, format):
        w = sub.dim.x//1.5-5
        self.pan = Pannel(sub.dim.x-w, 2, w, sub.dim.y-4, "black", displaySurface=sub.screen, parent=sub)
        self.height = self.pan.sub.dim.y
        self.screen = self.pan.screen
        self.title = ""
        self.value = value
        self._type = _type
        self.show = True
        self.format = format
        self.unpack()
        #print(f"{_type} - {value}")
    def get_value(self): 
        return f"{self.title}{self.value}"
    def unpack(self):
        v = self.value
        if '=' in v:
            self.title = v.split("=")[0]+"="
            self.value = v.split("=")[1]
        else: self.value = v
        #determin
        if self.format is not None:
            if not is_type(self.value, self.format): self.show = False
    def update(self): pass
    def render(self): self.pan.render()

class IntInput(Input):
    def __init__(self, sub, _type, value):
        super().__init__(sub, _type, value, int)
        self.input = self.pan.add_object(TextInput(btn(0, 0, self.pan.dim.x, self.pan.dim.y, "black", str(self.value), "white", self.height-5, "white", -1, 2, True, sub=self.pan.sub)))
    def update(self):
        self.input.update()
        self.input.btn.text.set_text(format_int(self.input.btn.text.text))
        self.value = self.input.btn.text.text
    
class Undefined(Input):
    def __init__(self, sub, _type, value):
        super().__init__(sub, _type, value, None)
        self.text = self.pan.add_object(Text(self.height-5, "undefined", "white", Vector2D(self.pan.dim.x//2, self.pan.dim.y//2)))
    def get_value(self): return None


def is_type(text: str, _type: type | tuple[type, ...]) -> bool:
    try:
        value = ast.literal_eval(text)
        return isinstance(value, _type)
    except (ValueError, SyntaxError, MemoryError, RecursionError):
        return False

def format_int(text: str) -> str:
    digits = "".join(char for char in text if char.isdigit() or char=="-")
    return digits.lstrip("0") or "0"

Types: dict[str, any] = {
    "int": IntInput

}

Formats: dict[str, any] = {
    "format_int": format_int
}
