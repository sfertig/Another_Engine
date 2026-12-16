import pygame

from PyScene import Vector2D
import ast
import inspect

import PyScene as py

from ...Net import Net, _project
from ...utils import *
from .AgrInputs import *

Project: _project = None


def get_constructor_inputs(source, _type, project):
    custom = not hasattr(py, _type)
    source = source.strip()
    pos_values = []
    kw_values = {}

    try:
        tree = ast.parse(source)
        stmt = tree.body[0]
        call_node = (
            stmt.value
            if isinstance(stmt, (ast.Assign, ast.AnnAssign, ast.Expr))
            else None
        )
        if isinstance(call_node, ast.Call):
            pos_values = [ast.get_source_segment(source, arg) for arg in call_node.args]
            for kw in call_node.keywords:
                if kw.arg is not None:
                    kw_values[kw.arg] = ast.get_source_segment(source, kw)
    except (SyntaxError, IndexError):
        pass

    names = []
    types = {}
    if custom:
        code_content = "\n".join(project.objects[_type].get("code", []))
        try:
            tree = ast.parse(code_content)
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef) and node.name == "__init__":
                    for arg in node.args.args:
                        if arg.arg == "self":
                            continue
                        names.append(arg.arg)
                        types[arg.arg] = (
                            ast.unparse(arg.annotation)
                            if arg.annotation
                            else "undefined"
                        )
                    break
        except SyntaxError:
            pass
    else:
        obj = getattr(py, _type)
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

    match = {}
    for idx, name in enumerate(names):
        if idx < len(pos_values):
            match[name] = [pos_values[idx], types.get(name, "undefined")]
        elif name in kw_values:
            match[name] = [kw_values[name], types.get(name, "undefined")]
    return match


def build_constructor_line(obj_name, _type, args):
    return f"        self.{obj_name} = {_type}({', '.join(args)})"


def _format_position_value(value, annotation):
    value = float(value)
    if annotation == "int":
        return str(round(value))
    if value.is_integer():
        return str(int(value))
    return repr(value)


def update_constructor_position(line, obj_name, _type, obj, pos_data, project):
    source = line.strip()
    tree = ast.parse(source)
    statement = tree.body[0]
    call = getattr(statement, "value", None)
    if not isinstance(call, ast.Call):
        raise ValueError("Expected a constructor assignment")
    if any(isinstance(argument, ast.Starred) for argument in call.args):
        raise ValueError("Cannot update a constructor using *args")
    if any(keyword.arg is None for keyword in call.keywords):
        raise ValueError("Cannot update a constructor using **kwargs")

    inputs = get_constructor_inputs(source, _type, project)
    keyword_names = {keyword.arg for keyword in call.keywords}
    vector_params = [
        name
        for name, annotation in pos_data
        if name in ("pos", "position") and annotation == "Vector2D"
    ]
    if vector_params:
        x = _format_position_value(obj.pos.x, "float")
        y = _format_position_value(obj.pos.y, "float")
        updates = {vector_params[0]: f"Vector2D({x}, {y})"}
    else:
        updates = {}
        for name, annotation in pos_data:
            if name in ("x", "y"):
                value = obj.pos.x if name == "x" else obj.pos.y
                updates[name] = _format_position_value(value, annotation)
    if not updates:
        raise ValueError("No supported position parameters were found")

    parameters = inspect.signature(obj.__class__.__init__).parameters
    for name, value in updates.items():
        existing = inputs.get(name)
        if existing is None:
            parameter = parameters.get(name)
            if parameter is None:
                raise ValueError(f"Position parameter {name!r} is not in the constructor")
            if parameter.kind == inspect.Parameter.POSITIONAL_ONLY:
                raise ValueError(f"Cannot add omitted positional-only parameter {name!r}")
            inputs[name] = [f"{name}={value}", dict(pos_data).get(name, "undefined")]
        else:
            existing[0] = f"{name}={value}" if name in keyword_names else value

    return build_constructor_line(
        obj_name,
        _type,
        [input_value[0] for input_value in inputs.values()],
    )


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

    def get_inputs(self):
        return get_constructor_inputs(self.line, self._type, Project)

    def set_line(self):
        line = build_constructor_line(
            self.obj,
            self._type,
            [str(arg.get_value()) for arg in self.args],
        )
        #print(f"saved line: {line}")
        Project.scenes[self.name]["code"][self.num] = line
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

