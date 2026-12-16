import pygame
import ast
import colorsys
from PyScene import Vector2D, Color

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
    def eval(self):
        #determin
        if self.format is not None:
            if not is_type(self.value, self.format): 
                print(f"value: {self.value} not type: {self.format} | {type(self.value)}")
                self.show = False
    def update(self): pass
    def render(self): self.pan.render()

class IntInput(Input):
    def __init__(self, sub, _type, value):
        super().__init__(sub, _type, value, int)
        #self.value = int(self.value)
        self.eval()
        self.input = self.pan.add_object(TextInput(btn(0, 0, self.pan.dim.x, self.pan.dim.y, "black", str(self.value), "white", self.height-5, "white", -1, 2, True, sub=self.pan.sub)))
    def update(self):
        self.input.update()
        self.input.btn.text.set_text(format_int(self.input.btn.text.text))
        self.value = self.input.btn.text.text

class StringInput(Input):
    def __init__(self, sub, _type, value):
        super().__init__(sub, _type, value, str)
        self.eval()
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
            format_float(self.value.split(",")[0].split("(")[1]),
            format_float(self.value.split(",")[1])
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
            format_float(self.x.btn.text.text),
            format_float(self.y.btn.text.text)
        ]
        self.x.btn.text.set_text(self.value[0])
        self.y.btn.text.set_text(self.value[1])

class ColorInput(Input):
    def __init__(self, sub, _type, value):
        super().__init__(sub, _type, value, Color)
        if not self.show:
            return

        # Parse initial RGB values
        v = self.value
        self.value = [
            int(format_int(v.split(",")[0])),
            int(format_int(v.split(",")[1])),
            int(format_int(v.split(",")[2]))
        ]
        self.display = self.value.copy()

        # Layout dimensions inside self.pan
        preview_w = 20
        self.preview_rect = pygame.Rect(0, 0, preview_w, self.height)

        swatch_size = min(20, self.height)
        swatch_gap = 2
        swatches_width = swatch_size * 2 + swatch_gap

        bar_x = preview_w + 2
        bar_w = max(1, int(self.width - bar_x - swatches_width - 4))
        self.bar_rect = pygame.Rect(bar_x, 0, bar_w, self.height)

        swatches_x = self.bar_rect.right + 4
        swatches_y = (self.height - swatch_size) // 2
        self.color_swatches = [
            (pygame.Rect(swatches_x, swatches_y, swatch_size, swatch_size), [255, 255, 255]),
            (pygame.Rect(swatches_x + swatch_size + swatch_gap, swatches_y, swatch_size, swatch_size), [0, 0, 0]),
        ]

        # Pre-render the rainbow HSV gradient bar
        self.gradient_surface = pygame.Surface((self.bar_rect.width, self.bar_rect.height))
        for x in range(self.bar_rect.width):
            hue = x / self.bar_rect.width
            rgb = colorsys.hsv_to_rgb(hue, 1.0, 1.0)
            color = (int(rgb[0] * 255), int(rgb[1] * 255), int(rgb[2] * 255))
            pygame.draw.line(self.gradient_surface, color, (x, 0), (x, self.bar_rect.height))

    def get_value(self):
        if not self.show:
            return None
        return f"{self.title}Color({self.value[0]}, {self.value[1]}, {self.value[2]})"

    def update(self):
        if not self.show:
            return

        self.display = self.value.copy()
        pos = self.pan.sub.local_mouse_pos().to_int()

        # Check if mouse is inside this panel's local bounds
        if 0 <= pos[0] < self.width and 0 <= pos[1] < self.height:
            # 1. Check white/black swatches
            for swatch_rect, color in self.color_swatches:
                if swatch_rect.collidepoint(pos):
                    self.display = color
                    if Net.click:
                        self.value = color.copy()
                    return

            # 2. Check rainbow gradient bar
            if self.bar_rect.collidepoint(pos):
                local_x = pos[0] - self.bar_rect.x
                local_y = pos[1] - self.bar_rect.y
                picked = self.gradient_surface.get_at((local_x, local_y))[:3]
                self.display = list(picked)
                if Net.click:
                    self.value = list(picked)

    def render(self):
        self.pan.render(render_sub=False)
        if not self.show:
            return

        # Draw current/hovered color preview
        pygame.draw.rect(self.screen, self.display, self.preview_rect)
        pygame.draw.rect(self.screen, "white", self.preview_rect, 1)

        # Draw rainbow gradient bar
        self.screen.blit(self.gradient_surface, self.bar_rect.topleft)

        # Draw white and black swatches with a subtle border so black is visible
        for swatch_rect, color in self.color_swatches:
            pygame.draw.rect(self.screen, color, swatch_rect)
            pygame.draw.rect(self.screen, "white", swatch_rect, 1)
        self.pan.sub.render()
    
class Undefined(Input):
    def __init__(self, sub, _type, value):
        super().__init__(sub, _type, value, None)
        self.text = self.pan.add_object(Text(self.height-5, "undefined", "white", Vector2D(self.pan.dim.x//2, self.pan.dim.y//2)))
    def get_value(self): return None

def is_type(text: str, target_type: type) -> bool:
    cleaned = text.strip()
    
    # 1. Try built-in literals first (e.g., "42", "'hello'", "[1, 2]")
    try:
        value = ast.literal_eval(cleaned)
        return type(value) is target_type
    except (ValueError, SyntaxError, MemoryError, TypeError):
        pass

    # 2. Fall back to constructor calls (e.g., "Vector2D(0, 0)", "int(42)")
    try:
        tree = ast.parse(cleaned, mode="eval").body
        if isinstance(tree, ast.Call) and isinstance(tree.func, ast.Name):
            if tree.func.id == target_type.__name__:
                args = [ast.literal_eval(arg) for arg in tree.args]
                kwargs = {kw.arg: ast.literal_eval(kw.value) for kw in tree.keywords}
                instance = target_type(*args, **kwargs)
                return type(instance) is target_type
    except Exception:
        return False

    return False

def format_int(text: str) -> str:
    digits = "".join(char for char in text if char.isdigit() or char=="-")
    return digits.lstrip("0") or "0"


def format_float(text: str) -> str:
    text = text.strip()
    sign = "-" if text.startswith("-") else ""
    number = "".join(char for char in text.lstrip("-") if char.isdigit() or char == ".")
    if "." in number:
        whole, fraction = number.split(".", 1)
        whole = whole.lstrip("0") or "0"
        fraction = fraction.replace(".", "")
        return f"{sign}{whole}.{fraction}"
    return sign + (number.lstrip("0") or "0")


Types: dict[str, any] = {
    "int": IntInput,
    "str": StringInput,
    "Vector2D": VectorInput,
    "Color": ColorInput

}

Formats: dict[str, any] = {
    "format_int": format_int
}
