import pygame
from PyScene import Vector2D

from ...Net import Net, _project
from ...utils import *

from .CodeLine import CodeLine

Project: _project = None
PAIRS = {"(": ")", "[": "]", "{": "}", "'": "'", '"': '"'}

class CodePannel:
    def __init__(self, x, y, w, h, name, _type, project, pan: Pannel):
        global Project
        Project = project

        self.pos = Vector2D(x, y)
        self.dim = Vector2D(w, h)
        self.pan = Pannel(x, y, w, h, (18, 19, 20), "black", 5, displaySurface=pan.sub.screen, parent=pan.sub)

        self.name = name
        self._type = _type

        self.fontSize = 40
        self.font = pygame.font.SysFont("consolas", self.fontSize)
        self.fontWidth = self.font.size("w")[0]

        self.code: list[CodeLine] = []
        self.outline = None
        self.d = False

        self.cursorTimer = Timer(0.5, True)
        self.cursorVis = False
        self.cursorIndex = 0
        self.cursory = 0

        #key buffers
        self.buf_back = 0

        self.gen()
        self.cursorPos = [(55, 2), (55, self.code[-1].sub.dim.y)]
        self.sellecting = False
        self.has_selection = False
        self.mstart = (0, 0) #cursorIndex, cursory

    def set_cursor_pos(self):
        height = self.code[-1].sub.dim.y
        x = 55 + self.fontWidth * self.cursorIndex
        y = self.cursory * height
        self.cursorPos = [
            (x, y),
            (x, y + height),
        ]

    def _activate_line(self, row):
        self.code[self.cursory].set_active(False)
        self.cursory = row
        line = self.code[row]
        line.set_active(True)
        return line

    def update_cursor_vis(self):
        self.cursorTimer.update()
        if self.cursorTimer.done:
            self.cursorVis = not self.cursorVis
            self.cursorTimer.start()

    def cursor_navigation(self, line: CodeLine, index: int):
        shift = bool(pygame.key.get_mods() & pygame.KMOD_SHIFT)
        bounds = self._selection_bounds()
        moving = any(Keys.is_pressed(key) for key in (Keys.left, Keys.right, Keys.up, Keys.down))
        if bounds is not None and moving and not shift:
            start, end = bounds
            target = start if Keys.is_pressed(Keys.left) or Keys.is_pressed(Keys.up) else end
            self._activate_line(target[0])
            self.cursorIndex = target[1]
            self._clear_selection()
            self._vis()
            return

        if not self.has_selection and not self.sellecting:
            self.mstart = (self.cursorIndex, self.cursory)

        # arrow keys (up / down)
        if Keys.is_pressed(Keys.up): dir = -1
        elif Keys.is_pressed(Keys.down): dir = 1
        else: dir = 0
        if (dir < 0 and index > 0) or (dir > 0 and index < len(self.code) - 1):
            line = self._activate_line(index + dir)
            self.cursorIndex = len(line.text.text)
            self._vis()
        #arrow keys (left / right)
        if Keys.is_pressed(Keys.left): 
            self.cursorIndex -= 1
            if self.cursorIndex < 0 and self.cursory > 0:
                line = self._activate_line(self.cursory - 1)
                self.cursorIndex = len(line.text.text)
                self._vis()
        elif Keys.is_pressed(Keys.right): 
            self.cursorIndex+=1
            if self.cursorIndex > len(self.code[self.cursory].text.text) and self.cursory < len(self.code)-1:
                line = self._activate_line(self.cursory + 1)
                self.cursorIndex = 0
                self._vis()

        if shift:
            self.has_selection = self.mstart != (self.cursorIndex, self.cursory)
            self._update_selection_rects()
        elif not self.has_selection and not self.sellecting:
            self.mstart = (self.cursorIndex, self.cursory)

    def _update_cursor(self, i):
        if i is None:
            self.cursorVis = False
            return
        self.cursory = i
        line: CodeLine = self.code[i]
        if Net.mouse_down:
            self._vis()
            #set index (x)
            w = round((line.sub.local_mouse_pos().x - 55) / self.fontWidth)
            if w > len(line.text.text): self.cursorIndex = len(line.text.text)
            else: self.cursorIndex = w
            #set y
            y = self.pan.sub.local_mouse_pos().y//self.code[-1].sub.dim.y
            if y != self.cursory and y in range(len(self.code)-1):
                line = self._activate_line(y)
                i = y

        self.update_cursor_vis()
        self.cursor_navigation(line, i)
        self.set_cursor_pos()

    def _vis(self):
        self.cursorVis = True
        self.cursorTimer.start()

    def _refresh_cursor(self):
        self._vis()
        self.set_cursor_pos()

    def _reindex_lines(self, start=0):
        height = self.code[0].sub.dim.y
        for row, line in enumerate(self.code[start:], start):
            line.set_num(row + 1)
            line.set_y(row * height)

    def _change_indent(self, row, shift):
        line = self.code[row]
        text = line.text.text
        if shift:
            removed = 1 if text.startswith("\t") else min(4, len(text) - len(text.lstrip(" ")))
            if not removed:
                return 0
            line.set_text(text[removed:])
            return -removed
        line.set_text("    " + text)
        return 4

    def _selection_bounds(self):
        if not self.has_selection:
            return None
        start = (int(self.mstart[1]), int(self.mstart[0]))
        end = (int(self.cursory), int(self.cursorIndex))
        if start == end:
            return None
        if start > end:
            start, end = end, start
        return start, end

    def _clear_selection(self):
        for line in self.code:
            line.selectRect = None
        self.sellecting = False
        self.has_selection = False
        self.mstart = (self.cursorIndex, self.cursory)

    def _update_selection_rects(self):
        bounds = self._selection_bounds()
        if bounds is None:
            for line in self.code:
                line.selectRect = None
            return

        start, end = bounds
        for row, line in enumerate(self.code):
            if row < start[0] or row > end[0]:
                line.selectRect = None
                continue

            text = line.text.text
            start_index = start[1] if row == start[0] else 0
            end_index = end[1] if row == end[0] else len(text)
            start_index = max(0, min(start_index, len(text)))
            end_index = max(0, min(end_index, len(text)))
            if start_index >= end_index:
                line.selectRect = None
                continue

            x = 55 + self.font.size(text[:start_index])[0]
            width = self.font.size(text[start_index:end_index])[0]
            line.selectRect = pygame.Rect(x, 0, width, line.sub.dim.y)

    def _selected_text(self, bounds):
        start, end = bounds
        lines = [line.text.text for line in self.code[start[0]:end[0] + 1]]
        lines[0] = lines[0][start[1]:]
        if len(lines) == 1:
            return lines[0][:end[1] - start[1]]
        lines[-1] = lines[-1][:end[1]]
        return "\n".join(lines)

    def _replace_range(self, start, end, replacement, cursor_offset):
        if start > end:
            start, end = end, start

        start_row = max(0, min(start[0], len(self.code) - 1))
        end_row = max(start_row, min(end[0], len(self.code) - 1))
        start_column = max(0, min(start[1], len(self.code[start_row].text.text)))
        end_column = max(0, min(end[1], len(self.code[end_row].text.text)))

        prefix = self.code[start_row].text.text[:start_column]
        suffix = self.code[end_row].text.text[end_column:]
        parts = replacement.split("\n")
        if len(parts) == 1:
            new_texts = [prefix + parts[0] + suffix]
        else:
            new_texts = [prefix + parts[0], *parts[1:-1], parts[-1] + suffix]

        old_lines = self.code[start_row:end_row + 1]
        line_height = self.code[0].sub.dim.y
        new_lines = []
        for offset, text in enumerate(new_texts):
            if offset < len(old_lines):
                line = old_lines[offset]
            else:
                line = CodeLine(
                    (start_row + offset) * line_height,
                    self.pan,
                    start_row + offset + 1,
                    self.name,
                    self._type,
                    self.font,
                    self.fontSize,
                    Project
                )
                self.pan.add_object(line)
            line.set_text(text)
            new_lines.append(line)

        for line in old_lines[len(new_lines):]:
            self.pan.remove_object(line)

        self.code[start_row:end_row + 1] = new_lines
        self._reindex_lines(start_row)

        before_cursor = replacement[:max(0, min(cursor_offset, len(replacement)))]
        self.cursory = min(start_row + before_cursor.count("\n"), len(self.code) - 1)
        self.cursorIndex = len(before_cursor.rsplit("\n", 1)[-1])
        if "\n" not in before_cursor:
            self.cursorIndex += start_column
        self.cursorIndex = min(self.cursorIndex, len(self.code[self.cursory].text.text))

        for row, line in enumerate(self.code):
            line.set_active(row == self.cursory)
        self.d = True
        self._clear_selection()
        self._refresh_cursor()

    def _insert_text(self, text):
        closing = PAIRS.get(text)
        replacement = text + closing if closing else text
        cursor_offset = len(text)
        position = (self.cursory, self.cursorIndex)
        self._replace_range(position, position, replacement, cursor_offset)

    def handle_tab(self, shift=False):
        bounds = self._selection_bounds()
        if bounds is None:
            if shift:
                delta = self._change_indent(self.cursory, shift)
                if not delta:
                    return
                self.cursorIndex = max(0, self.cursorIndex + delta)
            else:
                line = self.code[self.cursory]
                text = line.text.text
                line.set_text(text[:self.cursorIndex] + "    " + text[self.cursorIndex:])
                self.cursorIndex += 4
            self.d = True
            self.mstart = (self.cursorIndex, self.cursory)
            self._refresh_cursor()
            return

        start, end = bounds
        last_row = end[0] if end[1] else end[0] - 1
        last_row = max(start[0], last_row)
        deltas = {}
        for row in range(start[0], last_row + 1):
            delta = self._change_indent(row, shift)
            if delta:
                deltas[row] = delta

        def adjust_endpoint(endpoint):
            column, row = endpoint
            delta = deltas.get(int(row), 0)
            return max(0, column + delta), row

        self.mstart = adjust_endpoint(self.mstart)
        self.cursorIndex, self.cursory = adjust_endpoint((self.cursorIndex, self.cursory))
        if deltas:
            self.d = True
            self._update_selection_rects()
            self._refresh_cursor()

    def match_tab(self):
        if self.cursory == 0:
            return
        line: CodeLine = self.code[self.cursory]
        previous = self.code[self.cursory - 1].text.text
        indent = 4 if previous.endswith(":") else len(previous) - len(previous.lstrip(" "))
        line.set_text(" " * indent + line.text.text.strip())
        line.DIRTY = True
        self.d = True
        self.cursorIndex = len(line.text.text) - len(line.text.text.lstrip(" "))
        self.mstart = (self.cursorIndex, self.cursory)

    def handle_enter(self):
        bounds = self._selection_bounds()
        if bounds is None:
            position = (int(self.cursory), int(self.cursorIndex))
            bounds = (position, position)
        self._replace_range(bounds[0], bounds[1], "\n", 1)
        self.match_tab() # <- match indentation of line above

    def handle_backspace(self):
        bounds = self._selection_bounds()
        if bounds is not None:
            self._replace_range(bounds[0], bounds[1], "", 0)
            return

        line: CodeLine = self.code[self.cursory]
        text = line.text.text

        # Case 1: Cursor is mid-line -> delete a 'tab' (4 spaces) or one character to the left
        if self.cursorIndex > 0:
            removed = 4 if self.cursorIndex >= 4 and text[self.cursorIndex - 4:self.cursorIndex] == "    " else 1
            line.set_text(text[:self.cursorIndex - removed] + text[self.cursorIndex:])
            self.cursorIndex -= removed
            self.mstart = (self.cursorIndex, self.cursory)
            self._refresh_cursor()
            return

        # Case 2: Cursor is at start of line (cursorIndex == 0) and not on the first line -> merge up
        if self.cursory > 0:
            prev_line: CodeLine = self.code[self.cursory - 1]
            prev_text = prev_line.text.text

            new_cursor_x = len(prev_text)
            prev_line.set_text(prev_text + text)
            prev_line.set_active(True)

            self.code.pop(self.cursory)
            self.pan.remove_object(line)

            self._reindex_lines(self.cursory)

            self.cursory -= 1
            self.cursorIndex = new_cursor_x
            self.mstart = (self.cursorIndex, self.cursory)
            self.d = True
            self._refresh_cursor()

    def gen(self):
        for line in self.code:
            self.pan.remove_object(line)
        self.code.clear()
        if self.outline is not None:
            self.pan.remove_object(self.outline)
        #test
        y = 0
        for i in range(len(getattr(Project, self._type+"s")[self.name]["code"])):
            self.code.append(self.pan.add_object(CodeLine(y, self.pan, i+1, self.name, self._type, self.font, self.fontSize, Project)))
            y+=self.code[-1].sub.dim.y
        self.outline = Rect(0, 0, self.pan.dim.x, self.pan.dim.y, (0, 0, 0), 2)
        self.pan.add_object(self.outline)
        self.cursorTimer.start()
        self.cursorVis = True
        self.cursorIndex = 0
        self.cursory = 0

    def handle_sellect(self):
        if not self.sellecting and pygame.mouse.get_pressed()[0]:
            self._clear_selection()
            self.sellecting = True
        elif self.sellecting and not pygame.mouse.get_pressed()[0]: self.sellecting = False
        elif self.sellecting:
            self.has_selection = self.mstart != (self.cursorIndex, self.cursory)
            self._update_selection_rects()

    def update(self):
        self.update_buffers()
        skip_keys = {pygame.K_TAB}
        selected_text_events = []
        if self._selection_bounds() is not None and not Keys.is_held(Keys.control):
            for event in Net.events:
                if (
                    event.type == pygame.KEYDOWN
                    and event.key not in (pygame.K_TAB, pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_BACKSPACE)
                    and event.unicode
                ):
                    selected_text_events.append(event)
                    skip_keys.add(event.key)

        active = None
        for index, line in enumerate(self.code):
            line.update(self.cursorIndex, skip_keys)
            if line.active:
                active = index
                self.cursorIndex = line.i
            if line.DIRTY: self.d = True

        self._update_cursor(active)
        for event in selected_text_events:
            bounds = self._selection_bounds()
            if bounds is None:
                self._insert_text(event.unicode)
                continue

            selected = self._selected_text(bounds)
            closing = PAIRS.get(event.unicode)
            replacement = event.unicode + selected + closing if closing else event.unicode
            cursor_offset = len(event.unicode) + len(selected) if closing else len(event.unicode)
            self._replace_range(bounds[0], bounds[1], replacement, cursor_offset)

        if Keys.is_pressed(Keys.enter): self.handle_enter()
        if Keys.is_held(Keys.backspace) and self.buf_back == 0: 
            self.handle_backspace()
            self.buf_back = 1
        elif not Keys.is_held(Keys.backspace): self.buf_back = 0
        if Keys.is_pressed(Keys.tab) and not Keys.is_held(Keys.control):
            self.handle_tab(bool(pygame.key.get_mods() & pygame.KMOD_SHIFT))
        if Keys.is_held(Keys.left) or Keys.is_held(Keys.right): self._vis()
        self.handle_sellect()

        if self.d:
            self.d = False
            for line in self.code:
                line.DIRTY = False
                line.set_line()
            code = getattr(Project, self._type + "s")[self.name]["code"]
            del code[len(self.code):]

    def render(self, screen):
        self.pan.render(render_sub=False)

        #cursor
        if self.cursorVis: pygame.draw.line(self.pan.sub.screen, "white", *self.cursorPos, width=2)
        
        self.pan.sub.render()

    def update_buffers(self):
        self.buf_back = max(0, self.buf_back - 10 * Net.dt)


