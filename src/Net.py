import pygame
import os
import sys
from PyScene import Vector2D
import json
import copy

from .utils import DEFAULTPROJECT, DEFAULTSCENE, DEFAULTOBJECT


class _Net:
    def __init__(self):
        self.screen: pygame.Surface = None
        self.screen_rect: pygame.Rect = None
        self.screen_size: Vector2D = None
        self.clock: pygame.time.Clock = None
        self.dt: float = None
        self.events = None

        self.mouse_down = False
        self.click = False
        self._y = 0
        self.scroll = 0

        #file stuff
        self.save_dir: str = None

        self.cursor = pygame.SYSTEM_CURSOR_ARROW
        self._last_cursor = None

        self.VERSION = "0.0.1"

        self.manager = None # <- to return to manager after editor

    def reset(self):
        pygame.quit()
        pygame.init()

    def update(self, esc=True):
        self.scroll = 0
        _esc = False
        self.cursor = pygame.SYSTEM_CURSOR_ARROW
        self.click = False
        self.events = pygame.event.get()
        self.dt = self.clock.tick(60) / 1000.0
        for event in self.events:
            if event.type == pygame.QUIT:
                if esc: sys.exit()
                else: _esc = True
            elif event.type == pygame.MOUSEBUTTONDOWN: 
                if event.button == 1: 
                    self.mouse_down = True
            elif event.type == pygame.MOUSEBUTTONUP and self.mouse_down: 
                if event.button == 1: 
                    self.mouse_down = False
                    self.click = True
            elif event.type == pygame.MOUSEWHEEL: self.scroll = -event.y
        return _esc

    def mouse_cursor(self):
        if self.cursor != self._last_cursor:
            pygame.mouse.set_cursor(self.cursor)
            self._last_cursor = self.cursor

    def folder_name(self, name):
        _text = name
        #make the text folder safe
        for char in ["\\", "/", ":", "*", "?", "\"", "<", ">", "|", ".", " ", "#", "%", "$", "&", "@", "!", "^"]:
            _text = _text.replace(char, "_")
        _text += ".engine"
        return _text


Net: _Net = _Net()

#editor stuff

class _project:
    def __init__(self, name: str):
        self.name = name
        self.folder = name+".engine"
        self.path = f"{Net.save_dir}/{self.folder}/"

        #load json data
        self.load()
        #self._updateProject()

        #reload flags
        self.RLD_MANAGER = False #reloads managerTab fo new / del files
        self.RLD_SELF = False #reloads self
        self.RLD_VIS = False #reloads visual scene
        self.OPN_TB = {"check": False, "type": None, "name": None}
        self.CLS_TB = {"check": False, "type": None, "name": None}
        self.CHNG_NEWOBJ = {"check": False, "name": None, "line": 0}

    def load(self):
        with open(self.path+"_project.json", "r") as f:
            self.project = json.load(f)
        #load scenes
        self.scenes = {}
        for scene in os.listdir(self.path+"scenes/"):
            if not scene.endswith(".py"): continue
            with open(self.path+"scenes/"+scene, "r") as f:
                if not scene.endswith(".py"): continue
                code = f.read()  # read the entire content of the .py file as a string
                data = copy.deepcopy(DEFAULTSCENE)
                data["name"] = scene.split(".")[0]
                data["code"] = code.split("\n")
                self.scenes[scene.split(".")[0]] = data


        #objs
        self.objects = {}
        for obj in os.listdir(self.path+"objects/"):
            if not obj.endswith(".py"): continue
            with open(self.path+"objects/"+obj, "r") as f:
                if not obj.endswith(".py"): continue
                code = f.read()  # read the entire content of the .py file as a string
                data = copy.deepcopy(DEFAULTOBJECT)
                data["name"] = obj.split(".")[0]
                data["code"] = code.split("\n")
                self.objects[obj.split(".")[0]] = data

    def save(self):
        self._saveFile(self.project, self.path+"_project.json")
        
        for scene, data in self.scenes.items():
            self._saveFile(data, self.path+"scenes/"+scene+".py") 

        for obj, data in self.objects.items():
            self._saveFile(data, self.path+"objects/"+obj+".py")
   

    def _saveFile(self, data, path):
        if data["changed"]:
            data["changed"] = False
            name = path.split("/")[-1].split(".")[0]
            print(f"Saved {name}")
            if path.endswith(".py"):
                with open(path, "w") as f:
                    f.write("\n".join(data["code"]))
            elif path.endswith(".json"):
                with open(path, "w") as f:
                    json.dump(data, f, indent=4)

    def _updateProject(self): #updates files with new keys
        #if self.project["version"] == Net.VERSION: return

        #ensure all folders exist
        for folder in ["_buildcache_", "objects", "scenes", "assets"]:
            if folder not in os.listdir(self.path):
                os.mkdir(self.path+folder)

        # start updating
        #self.project = self._update_file(self.project, DEFAULTPROJECT)

    def _update_file(self, data, newdata) -> dict:
        for key, value in newdata.items():
            # Check if the key exists in data and BOTH values are dictionaries
            if (
                key in data
                and isinstance(data[key], dict)
                and isinstance(value, dict)
            ):
                # Recursively update the nested dictionary
                self._update_file(data[key], value)
            else:
                # Otherwise, add the new key or overwrite the existing non-dict value
                data[key] = value

        return data

    def valid_name(self, name: str) -> bool:
        if name not in self.objects and name not in self.scenes:
            for char in name:
                if char in ["\\", "/", ":", "*", "?", "\"", "<", ">", "|", ".", " ", "#", "%", "$", "&", "@", "!", "^"]:
                    return False
            return True
        return False

    def new(self, name, _type_):
        data = copy.deepcopy(DEFAULTSCENE) if _type_ == "scene" else copy.deepcopy(DEFAULTOBJECT)
        data["name"] = name
        data["changed"] = True
        parent = "GameObj" if _type_ == "object" else "Scene"
        data["code"][3] = f"class {name}({parent}):"

        if _type_ == "scene":
            data["code"][5] = f"        super().__init__(\"{name}\")"

        path = self.path+_type_+"s/"+name+".py"
        with open(path, "w") as f:
            f.write("\n".join(data["code"]))

        getattr(self, _type_+"s")[name] = data
        print("[Project] - New "+_type_+" created: "+name)

    def Delete(self, name, _type_):
        if name not in self.scenes and name not in self.objects: return

        #check if main scene
        if self.project["main_scene"] == name: 
            self.project["main_scene"] = ""
            self.project["changed"] = True
            print("NOTICE: main scene deleted, configure one in settings")

        path = self.path+_type_+"s/"+name+".py"
        os.remove(path)

        cPath = self.path+"_buildcache_/"+name+".py"
        if os.path.exists(cPath):
            os.remove(cPath)

        del getattr(self, _type_+"s")[name]
        self.CLS_TB["check"] = True
        self.CLS_TB["name"] = name
        self.CLS_TB["type"] = _type_
        print("[Project] - "+_type_+" deleted: "+name)


