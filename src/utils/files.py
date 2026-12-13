import os
import sys
import importlib.util
from pathlib import Path
import ast

import PyScene as py 
from PyScene import *

def get_path() -> str: #path of project(s) storage
    """Stores save data in C:/Users/<Username>/.AnotherEngine_projects"""
    user_home = os.path.expanduser("~")
    return os.path.join(user_home, ".AnotherEngine_projects")

def init_save_dir(): 
    """creates the save directory if it doesn't exist"""
    path = get_path()
    exists = os.path.exists(path)
    
    # 1. Safe folder creation
    os.makedirs(path, exist_ok=True)

    return exists

DEFAULTPROJECT = {
  "project_name": "__name__",
  "version": "0.0.1",
  "export": {
    "windows_windowed": True
  },
  "window": {
    "width": 640,
    "height": 360,
    "fullscreen": False,
    "fps": 60,
    "bg_color": [0, 0, 255],
    "title": "__pyscene_default__"
  },
  "include_splashscreen": True,
  "main_scene": "main",
  "dirty": True,
  "changed": True,
  "lastOpen": ["main"]
}

DEFAULTSCENE = {
    "name": "__name__",
    "changed": True,
    "code": [
        "from PyScene import *",
        "import pygame",
        "",
        "class __name__(Scene)",
        "    def __init__(self):",
        "        super().__init__(\"__name__\")",
        "",
        "    def update(self):",
        "        pass",
        "",
        "    def render(self):",
        "        pass"
    ]
}

DEFAULTOBJECT = {
    "name": "__name__",
    "changed": True,
    "code": [
        "from PyScene import *",
        "import pygame",
        "",
        "class __name__(GameObj)",
        "    def __init__(self):",
        "        super().__init__(Vector2D(0, 0))",
        "",
        "    def update(self):",
        "        pass",
        "",
        "    def render(self, screen):",
        "        pass"
    ]
}

#region Load objs for vis scene pan
def import_class_from_path(file_path: str, class_name: str):
    # 1. Create a unique module name from the file stem
    module_name = Path(file_path).stem
    
    # 2. Load the module specification and create the module object
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load spec from {file_path}")
        
    module = importlib.util.module_from_spec(spec)
    
    # 3. Register in sys.modules (helps if the module uses relative imports)
    sys.modules[module_name] = module
    
    # 4. Execute the module to populate its attributes
    spec.loader.exec_module(module)
    
    # 5. Retrieve and return the class from the module
    return getattr(module, class_name)


def run_construct(imported_cls, construct_str: str, context: dict = None):
    context = context or {}
    # Add safe constructors you want to allow in the editor
    allowed_calls = {
        "Vector2D": Vector2D,
        "Color": Color,
        "Rect": Rect,
    }

    try:
        tree = ast.parse(construct_str, mode="eval").body
        if not isinstance(tree, ast.Call):
            raise ValueError("Not a valid constructor call")

        def eval_arg(node):
            # 1. Handle allowed constructor calls like Vector2D(32, 0) or Color(255, 0, 0)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                func_name = node.func.id
                if func_name in allowed_calls:
                    call_args = [eval_arg(a) for a in node.args]
                    call_kwargs = {kw.arg: eval_arg(kw.value) for kw in node.keywords}
                    return allowed_calls[func_name](*call_args, **call_kwargs)

            # 2. Handle variable names passed in context (e.g., 'c')
            if isinstance(node, ast.Name) and node.id in context:
                return context[node.id]

            # 3. Handle attribute access on objects in context (e.g., 'c.color')
            if isinstance(node, ast.Attribute):
                base_obj = eval_arg(node.value)
                return getattr(base_obj, node.attr)

            # 4. Fallback to standard literals (numbers, strings, tuples, lists)
            return ast.literal_eval(node)

        args = [eval_arg(arg) for arg in tree.args]
        kwargs = {kw.arg: eval_arg(kw.value) for kw in tree.keywords}
        return imported_cls(*args, **kwargs)

    except Exception as e:
        print(
            "[ERROR] - NOTICE: an error was caught when creating an object, object will not be shown"
        )
        print(e)
        return None


