import pygame
import os

import ast
import inspect
import textwrap

from PyScene import Vector2D

from ...Net import Net, _project
from ...utils import *
from .PropertiesPan import update_constructor_position

import PyScene as py 

Project: _project = None
findPos = {"pos": ["Vector2D"], "x": ["float", "int"], "y": ["float", "int"], "position": ["Vector2D"]}
findDim = { #name, shorthand key for width, height, or both
            "width": "w",
            "height": "h",
            "size": "b",
            "dim": "b",
            "rect": "b",
            "radius": "b",
            }

class VisualPannel:
    def __init__(self, x, y, w, h, objs, pan: Pannel, project, name):
        global Project
        Project = project

        self.zoom = 4.0
        self.display = SubScreen(x, y, w, h, "black", pan.screen, pan.sub) # <- sub that displays to ui
        self._rect = pygame.Rect(0, 0, w, h)
        self.cam = Vector2D(0, 0)
        #test objs
        py.Game.init(Project.project["window"]["width"], Project.project["window"]["height"], "none", _no_dir=True, _screenCam=False)
        self.screen = py.Game.screen
        py.Game.ui_screen = self.screen
        self._objs: dict = objs
        self.name = name
        self.objs: list[py.GameObj] = []
        self._obj_names: dict[int, str] = {}
        self.grid = Grid(self.screen, 16, Project.project["window"]["bg_color"])

        #mouse stuff
        self.click_pos = Vector2D(0, 0)
        self.down = False
        self.minZoom = 1.0
        self.maxZoom = 8.0
        self.DefaultZoom = self.zoom

        #obj selection / cool stuff!
        self.selecObj = SelectedObj()

    def gen(self):
        selected_name = self.selecObj.name if self.selecObj.selected else None
        self.selecObj = SelectedObj()
        #print(self._objs)
        py.Game.clear_all_objs()
        self.objs.clear()
        self._obj_names.clear()
        builds = os.listdir(Project.path+"scenes/") + os.listdir(Project.path+"objects/")
        for k, v in self._objs.items():
            line: str = Project.scenes[self.name]["code"][v[1]-1]
            #determine if file is built
            name, _type = k, v[0]
            if _type+".py" not in builds and not hasattr(py, _type):
                print(f"[VisualScenePannel] - NOTICE: no build file found for {name} ({_type})")
                continue
            if "=" not in line: continue

            construct = line.split("=", 1)[1].strip()
            if hasattr(py, _type):
                obj = run_construct(getattr(py, _type), construct)
            else:
                cls = import_class_from_path(Project.path+"objects/"+_type+".py", _type)
                obj = run_construct(cls, construct)
            if obj is not None: 
                self.objs.append(obj)
                self._obj_names[id(obj)] = name
                py.Game.objects.append(obj)
        py.Game._UpRenQ_()
        if selected_name is not None:
            for obj in self.objs:
                if self._obj_names[id(obj)] == selected_name:
                    mouse_pos = self.display.local_mouse_pos()
                    mpos = Vector2D(
                        mouse_pos.x / self.zoom + self.cam.x,
                        mouse_pos.y / self.zoom + self.cam.y,
                    )
                    self.selecObj = SelectedObj(
                        obj,
                        self._has_position(obj),
                        self._get_dimensions(obj),
                        mpos,
                        selected_name,
                    )
                    break
            

    def handle_dragging(self):
        if Keys.is_pressed(Keys.f):
            self.cam = Vector2D(0, 0)
            self.down = False
            self.zoom = self.DefaultZoom
            return
        if self.selecObj.selected: return  # Don't allow dragging if an object is selected
        mouse_down = pygame.mouse.get_pressed()[0]
        curr_pos = self.display.local_mouse_pos()
        if self.down and not mouse_down:
            self.down = False
            return  # mouse is up
        elif self.down and mouse_down:
            # Convert screen-space pointer movement into world-space camera movement.
            delta_x = (curr_pos.x - self.click_pos.x) / self.zoom
            delta_y = (curr_pos.y - self.click_pos.y) / self.zoom
            self.cam.x -= delta_x
            self.cam.y -= delta_y
            self.click_pos = curr_pos
        elif not self.down and mouse_down:
            # Only start dragging if the click began inside this panel
            w, h = self.display.screen.get_size()
            if 0 <= curr_pos.x <= w and 0 <= curr_pos.y <= h:
                self.down = True
                self.click_pos = curr_pos

    def handle_zoom(self):
        mouse_pos = self.display.local_mouse_pos()
        if Net.scroll != 0.0 and self._rect.collidepoint(mouse_pos.to_int()):
            old_zoom = self.zoom
            self.zoom = clamp(self.zoom-Net.scroll/10, self.minZoom, self.maxZoom)
            if self.zoom != old_zoom:
                self.cam.x += mouse_pos.x / old_zoom - mouse_pos.x / self.zoom
                self.cam.y += mouse_pos.y / old_zoom - mouse_pos.y / self.zoom

    def update(self) -> bool:
        self.handle_object_selection()
        mouse_pos = self.display.local_mouse_pos()
        mpos = Vector2D(
            mouse_pos.x / self.zoom + self.cam.x,
            mouse_pos.y / self.zoom + self.cam.y,
        )
        position_changed = False
        if self.selecObj.update(mpos):
            position_changed = self._write_selected_position()
        self.handle_dragging()
        self.handle_zoom()
        return position_changed

    def render(self, screen):
        #self.display.clear()
        self.screen.blit(self.grid.screen, (0, 0))
        self.display.clear()
        for obj in py.Game.render_queue:
            obj.render(self.screen)
        self.selecObj.render(self.screen)
        offset = (-round(self.cam.x * self.zoom), -round(self.cam.y * self.zoom))
        self.display.screen.blit(pygame.transform.scale_by(self.screen, self.zoom), offset)
        self.display.render()

    #region obj stuff
    def handle_object_selection(self):
        if not pygame.mouse.get_just_pressed()[0]: return
        mouse_pos = self.display.local_mouse_pos()
        mpos = Vector2D(
            mouse_pos.x / self.zoom + self.cam.x,
            mouse_pos.y / self.zoom + self.cam.y,
        )
        for obj in reversed(py.Game.render_queue):
            obj: py.GameObj
            args = self._has_position(obj)
            dim = self._get_dimensions(obj)
            if len(args) > 0 and obj.visible and dim != (0, 0):
                rect = pygame.Rect(obj.pos.to_int(), dim)
                if not rect.collidepoint(mpos.x, mpos.y): continue

                name = self._obj_names.get(id(obj))
                if name is None: continue
                self.selecObj = SelectedObj(obj, args, dim, mpos, name)
                return
        self.selecObj = SelectedObj()  # Deselect if no object was clicked

    def _write_selected_position(self) -> bool:
        selected = self.selecObj
        if not selected.selected or selected.name is None:
            return False
        obj_data = self._objs.get(selected.name)
        if obj_data is None:
            print(f"[VisualScenePannel] - ERROR: no scene entry found for {selected.name}")
            return False

        code = Project.scenes[self.name]["code"]
        line_index = obj_data[1] - 1
        try:
            updated_line = update_constructor_position(
                code[line_index],
                selected.name,
                obj_data[0],
                selected.obj,
                selected.posData,
                Project,
            )
        except (SyntaxError, TypeError, ValueError) as error:
            print(
                f"[VisualScenePannel] - ERROR: could not update position for "
                f"{selected.name}: {error}"
            )
            return False

        if updated_line != code[line_index]:
            code[line_index] = updated_line
            Project.scenes[self.name]["changed"] = True
        return True
        

    def _has_position(self, obj) -> list[tuple[str, str]]:
        # Grab only __init__ (or fallback to the whole class if __init__ isn't defined)
        target_obj = getattr(obj.__class__, "__init__", obj.__class__)
        try:
            source = inspect.getsource(target_obj)
        except (OSError, TypeError):
            return []

        tree = ast.parse(textwrap.dedent(source))
        func_def = tree.body[0]
        found_vars = []

        # 1. Check __init__ parameters (e.g., def __init__(self, pos: Vector2D))
        if isinstance(func_def, ast.FunctionDef):
            for arg in func_def.args.args:
                if arg.annotation:
                    ann_str = ast.unparse(arg.annotation)
                    if arg.arg in findPos and ann_str in findPos[arg.arg]:
                        found_vars.append((arg.arg, ann_str))

        # 2. Check annotated assignments inside __init__ (e.g., self.pos: Vector2D = ...)
        for node in ast.walk(func_def):
            if isinstance(node, ast.AnnAssign):
                var_name = None

                # Matches `pos: Vector2D = ...`
                if isinstance(node.target, ast.Name):
                    var_name = node.target.id
                # Matches `self.pos: Vector2D = ...`
                elif (
                    isinstance(node.target, ast.Attribute)
                    and isinstance(node.target.value, ast.Name)
                    and node.target.value.id == "self"
                ):
                    var_name = node.target.attr

                if var_name and var_name in findPos:
                    ann_str = ast.unparse(node.annotation)
                    if ann_str in findPos[var_name]:
                        found_vars.append((var_name, ann_str))

        return found_vars

    def _get_dimensions(self, obj) -> tuple[int, int]: #scan for dimension-related attributes in the obj
        width, height = 0, 0
        for attr_name in findDim:
            if hasattr(obj, attr_name):
                attr_value = getattr(obj, attr_name)
                if findDim[attr_name] == "w":
                    width = int(attr_value)
                elif findDim[attr_name] == "h":
                    height = int(attr_value)
                elif findDim[attr_name] == "b":
                    if isinstance(attr_value, (tuple, list)) and len(attr_value) == 2:
                        width, height = int(attr_value[0]), int(attr_value[1])
                    elif isinstance(attr_value, (py.Vector2D)):
                        width, height = int(attr_value.x), int(attr_value.y)
                    elif isinstance(attr_value, (pygame.Rect)):
                        width, height = int(attr_value.width), int(attr_value.height)
                    elif isinstance(attr_value, (py.Rect)):
                        width, height = int(attr_value.dim.x), int(attr_value.dim.y)
                    elif isinstance(attr_value, (int, float)):
                        width = height = int(attr_value)*2  # Assuming radius, so diameter is twice the radius
                

        return (width, height)


class Grid:
    def __init__(self, screen: pygame.Surface, size: int = 16, bg="blue"):
        self.size = size
        self.screen = pygame.Surface(screen.get_size())
        self.screen.fill(bg)
        w, h = screen.get_size()
        color = (50, 50, 50)

        # Vertical lines
        for x in range(0, w, self.size):
            pygame.draw.line(self.screen, color, (x, 0), (x, h))

        # Horizontal lines
        for y in range(0, h, self.size):
            pygame.draw.line(self.screen, color, (0, y), (w, y))

class SelectedObj:
    def __init__(
        self,
        obj: py.GameObj = None,
        posData: list[tuple[str, str]] = [],
        dimData: tuple[int, int] = (0, 0),
        mpos: Vector2D = Vector2D(0, 0),
        name: str = None,
    ):
        self.obj = obj
        self.selected = obj is not None
        self.posData = posData
        self.dimData = dimData
        self.name = name
        self.startMouse = mpos
        self.dragged = False
        self.rect = None
        if self.selected:
            self.rect = pygame.Rect((self.obj.pos.x-3, self.obj.pos.y-3), (self.dimData[0]+6, self.dimData[1]+6))

    def update(self, mpos: Vector2D) -> bool:
        if not self.selected: return False
        if Net.mouse_down:
            delta = mpos - self.startMouse
            self.startMouse = mpos
            if delta.x != 0 or delta.y != 0:
                self.obj.pos += delta
                self.rect.move_ip(delta.x, delta.y)
                self.dragged = True
        elif self.dragged:
            self.startMouse = mpos
            self.dragged = False
            return True
        else:
            self.startMouse = mpos
        return False

    def render(self, screen: pygame.Surface):
        if not self.selected: return
        pygame.draw.rect(screen, [227, 196, 57], self.rect, 1)

