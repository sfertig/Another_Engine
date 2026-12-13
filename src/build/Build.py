import pygame
import os
import sys
import json

from ..Net import Net

class BuildProject:
    def __init__(self, folder):
        self.write = FileData()
        self.buildFilePath = f"{Net.save_dir}/{folder}/build.py"
        self.projectPath = f"{Net.save_dir}/{folder}/_project.json"
        self.cache_path = f"{Net.save_dir}/{folder}/_buildcache_/"
        self.prj_path = f"{Net.save_dir}/{folder}/"
        self.folder = folder

    def gen(self):
        #gens main file
        self.message()
        self.gen_imports()
        #gen cache
        self.add_cache()

        self.gen_entry()

        self.writeFile()

    def add_cache(self):
        for file in os.listdir(self.prj_path+"scenes/"):
            if not file.endswith(".py"): continue
            with open(self.prj_path+"scenes/"+file, "r") as f:
                data = f.read()
            self.write.line(data)
        for file in os.listdir(self.prj_path+"objects/"):
            if not file.endswith(".py"): continue
            with open(self.prj_path+"objects/"+file, "r") as f:
                data = f.read()
            self.write.line(data)

    def message(self):
        self.write.line("#################################################")
        self.write.line("#-BUILT FILE, MANUAL EDITS WILL BE OVERWRITTEN-#")
        self.write.line("#################################################")

    def gen_imports(self):
        self.write.line("from PyScene import *")
        self.write.line("import os")
        self.write.line("import sys")
        self.write.line("import pygame", 1)

    def gen_entry(self):
        with open(self.projectPath, "r") as f:
            data = json.load(f)
        i = data["window"]
        self.write.nl()
        self.write.line("#ENTRY / START POINT", 1)
        self.write.line(f"Game.init({i['width']}, {i['height']}, '{i['title']}', "
            f"{i['bg_color']}, {i['fps']}, {i['fullscreen']}, True) #-starts game-", 1)
        #if there is a scene
        if data["main_scene"] != "":
            self.write.line(f"{data['main_scene']}()", 1)
        else: self.write.line("print('No start scene defined')#-no main scene-", 1)

        self.write.line("Game.Run(True)", 1)

    def writeFile(self):
        with open(self.buildFilePath, "w") as f:
            f.write(self.write.data)


class FileData:
    def __init__(self):
        self.data = ""
        self.tab = 0
    def line(self, text, nl=0):
        if self.tab > 0: self.data += "\t"*self.tab
        self.data += f"{text}\n"
        if nl > 0: self.nl(nl)
    def nl(self, count=1):
        self.data += "\n"*count
    def save(self, path):
        with open(path, "w") as f:
            f.write(self.data)
