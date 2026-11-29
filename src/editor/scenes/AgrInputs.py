import pygame
import ast
from PyScene import Vector2D

from ...Net import Net
from ...utils import *


class Input:
    def __init__(self, sub, _type: str, value: str, format):
        w = sub.dim.x//1.5-5
        self.pan = Pannel(sub.dim.x-w, 2, w, sub.dim.y-4, "black", displaySurface=sub.screen, parent=sub)
        self.height = self.pan.dim.y
        self.width = self.pan.dim.x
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

class StringInput(Input):
    def __init__(self, sub, _type, value):
        super().__init__(sub, _type, value, str)
        self.value = self.value.removeprefix('"').removesuffix('"')
        self.value = self.value.removeprefix("'").removesuffix("'")
        self.input = self.pan.add_object(TextInput(btn(0, 0, self.pan.dim.x, self.pan.dim.y, "black", str(self.value), "white", self.height-5, "white", -1, 2, True, sub=self.pan.sub)))
    def update(self):
        self.input.update()
        self.value = self.input.btn.text.text
    def get_value(self):
        return f"{self.title}\"{self.value}\""

class VectorInput(Input):
    def __init__(self, sub, _type, value):
        super().__init__(sub, _type, value, Vector2D)
        if not self.show: return
        #set value
        self.value = [
            str(format_int(self.value.split(",")[0].split("(")[1])),
            str(format_int(self.value.split(",")[1]))
        ]
        self.x = self.pan.add_object(TextInput(btn(0, 0, self.width//2-5, self.pan.dim.y, "black", self.value[0], "white", self.height-5, "white", -1, 2, True, sub=self.pan.sub)))
        self.y = self.pan.add_object(TextInput(btn(self.width//2+5, 0, self.width//2-5, self.pan.dim.y, "black", self.value[1], "white", self.height-5, "white", -1, 2, True, sub=self.pan.sub)))

    def get_value(self):
        if not self.show: return None
        else: return f"{self.title}Vector2D({self.value[0]}, {self.value[1]})"

    def update(self):
        self.x.update()
        self.y.update()
        self.value = [
            str(format_int(self.x.btn.text.text)),
            str(format_int(self.y.btn.text.text))
        ]
        self.x.btn.text.set_text(self.value[0])
        self.y.btn.text.set_text(self.value[1])
    
class Undefined(Input):
    def __init__(self, sub, _type, value):
        super().__init__(sub, _type, value, None)
        self.text = self.pan.add_object(Text(self.height-5, "undefined", "white", Vector2D(self.pan.dim.x//2, self.pan.dim.y//2)))
    def get_value(self): return None


def is_type(text: str, target_type: type) -> bool:
    try:
        # Parse the expression without executing it
        tree = ast.parse(text.strip(), mode="eval").body
        
        # Ensure it's a function/class call matching the class name
        if isinstance(tree, ast.Call) and isinstance(tree.func, ast.Name):
            if tree.func.id == target_type.__name__:
                # Ensure all arguments inside the parentheses are safe literals
                args = [ast.literal_eval(arg) for arg in tree.args]
                kwargs = {kw.arg: ast.literal_eval(kw.value) for kw in tree.keywords}
                
                # Attempt to instantiate to verify argument count/types match
                instance = target_type(*args, **kwargs)
                return isinstance(instance, target_type)
    except Exception:
        return False
    return False

def format_int(text: str) -> str:
    digits = "".join(char for char in text if char.isdigit() or char=="-")
    return digits.lstrip("0") or "0"

Types: dict[str, any] = {
    "int": IntInput,
    "str": StringInput,
    "Vector2D": VectorInput

}

Formats: dict[str, any] = {
    "format_int": format_int
}
