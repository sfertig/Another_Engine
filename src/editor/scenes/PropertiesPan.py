import pygame

from PyScene import Vector2D
import ast
import inspect

import PyScene as py

from ...Net import Net, _project
from ...utils import *
from .AgrInputs import *

Project: _project = None

class Properties:
    def __init__(self, w, sceneName, objName, _type, lineNum, pan: Pannel, project: _project):
        global Project
        Project = project

        self.pan = Pannel(pan.dim.x-w, 0, w, pan.dim.y, (39, 41, 48), displaySurface=pan.screen, parent=pan.sub)
        self.name = sceneName
        self.obj = objName
        self._type = _type
        self.num = lineNum-1

        self.line: str = Project.scenes[sceneName]["code"][lineNum-1].strip()
        #print(self.line)
        match = self.get_inputs()
        self.args: list[InputSlice] = []
        y = 5
        for name, v in match.items():
            obj = InputSlice(y, name, v[0], v[1], self.pan)
            self.args.append(obj)
            if obj.value.show:
                self.pan.add_object(obj)
                y += self.args[-1].sub.dim.y+5
        self.match = match
        for k, v in self.match.items():
            print(f"{k} - {v}")

    def get_inputs(self):
        custom = not hasattr(py, self._type)
        source = self.line.strip()
        
        # 1. Extract literal positional and keyword arguments safely using AST
        pos_values = []
        kw_values = {}
        
        try:
            tree = ast.parse(source)
            # Grab the expression (handles "self.player = player(...)", "p = player(...)", or "player(...)")
            stmt = tree.body[0]
            call_node = stmt.value if isinstance(stmt, (ast.Assign, ast.AnnAssign, ast.Expr)) else None

            if isinstance(call_node, ast.Call):
                # Extracts exact substring for positional args: 'Color(0, 0, 200)', '100'
                pos_values = [ast.get_source_segment(source, arg) for arg in call_node.args]
                
                # Extracts exact substring for keyword args including 'name=': 'pos=Vector2D(0, 0)', 'z_index=10'
                for kw in call_node.keywords:
                    if kw.arg is not None:  # Ignores **kwargs unpacking
                        kw_values[kw.arg] = ast.get_source_segment(source, kw)
        except (SyntaxError, IndexError):
            pass

        # 2. Retrieve parameter names and types (Unchanged)
        names = []
        types = {}

        if custom:
            code_content = "\n".join(Project.objects[self._type].get("code", []))
            try:
                tree = ast.parse(code_content)
                for node in ast.walk(tree):
                    if isinstance(node, ast.FunctionDef) and node.name == "__init__":
                        for arg in node.args.args:
                            arg_name = arg.arg
                            if arg_name == "self":
                                continue
                            names.append(arg_name)
                            if arg.annotation:
                                try:
                                    types[arg_name] = ast.unparse(arg.annotation)
                                except Exception:
                                    types[arg_name] = "undefined"
                            else:
                                types[arg_name] = "undefined"
                        break
            except SyntaxError:
                pass
        else:
            obj = getattr(py, self._type)
            sig = inspect.signature(obj.__init__)
            for name, param in sig.parameters.items():
                if name == "self":
                    continue
                names.append(name)
                if param.annotation != inspect.Parameter.empty:
                    ann = param.annotation
                    types[name] = ann.__name__ if hasattr(ann, "__name__") else str(ann)
                else:
                    types[name] = "undefined"

        # 3. Map both positional and keyword arguments to parameter names
        match = {}
        for idx, name in enumerate(names):
            t_str = types.get(name, "undefined")
            
            if idx < len(pos_values):
                match[name] = [pos_values[idx], t_str]
            elif name in kw_values:
                match[name] = [kw_values[name], t_str]

        return match

    def set_line(self):
        line = f"        self.{self.obj} = {self._type}("
        for arg in self.args:
            line += str(arg.get_value())+", "
        if len(self.args)>0: line = line[:-2]
        line += ")"
        #print(f"saved line: {line}")
        Project.scenes[self.name]["code"][self.num] = line
        Project.scenes[self.name]["dirty"] = True
        Project.scenes[self.name]["changed"] = True

    def update(self):
        for arg in self.args:
            if arg.value.show: arg.update()
        #test / debug
        for i in self.args:
            if i.get_value() != self.match[i._name][0]:
                self.set_line()
                Project.RLD_VIS = True
                self.match[i._name][0] = i.get_value() #stop repeat loops
                break

    def render(self, screen):
        self.pan.render()

class InputSlice:
    def __init__(self, y, name, value, _type, pan: Pannel):
        self.sub = SubScreen(5, y, pan.dim.x-10, 50, [29, 34, 41], pan.screen, pan.sub)
        self.screen = self.sub.screen
        self.name = Text(45, name+":", "white", Vector2D(3, 25), "midleft")
        self._name = name
        if _type in Types and value != "None":
            self.value = Types[_type](self.sub, _type, value)
        else: self.value = Undefined(self.sub, _type, value)
        self.default = value
        
    def get_value(self):        
        if type(self.value) != Undefined: 
            return self.value.get_value() if self.value.get_value() is not None else self.default
        else: return self.default

    def update(self):
        self.value.update()

    def render(self, screen):
        self.sub.clear()
        self.name.render(self.screen)
        self.value.render()
        self.sub.render()

