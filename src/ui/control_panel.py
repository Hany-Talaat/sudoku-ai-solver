"""Buttons, dropdowns and sliders of the right-hand panel (Phase 7, task 2).

The widgets are small and self-contained. ``ControlPanel`` lays them out and
forwards mouse events; every widget calls a handler from the ``handlers`` dict
given by ``app.py``, so this file never touches the solver or the replay.
"""
from __future__ import annotations

import math
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import pygame

from src.ui import theme
from src.ui.geometry import Box

Option = Tuple[str, str]        # (value, text shown)


def _left_click(event) -> bool:
    return event.type == pygame.MOUSEBUTTONDOWN and event.button == 1


# --------------------------------------------------------------------------- #
# widgets
# --------------------------------------------------------------------------- #

class Button:
    def __init__(self, box: Box, label: str, on_click: Callable[[], None],
                 kind: str = "normal", toggle: bool = False) -> None:
        self.box, self.label, self.on_click = box, label, on_click
        self.kind, self.toggle = kind, toggle
        self.enabled = True
        self.active = False         # toggle buttons: currently on
        self._pressed = False

    def handle(self, event) -> bool:
        if not self.enabled:
            return False
        if _left_click(event) and self.box.contains(event.pos):
            self._pressed = True
            return True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self._pressed:
            self._pressed = False
            if self.box.contains(event.pos):
                self.on_click()
            return True
        return False

    def draw(self, surface, fonts, mouse) -> None:
        hover = self.enabled and self.box.contains(mouse)
        if not self.enabled:
            fill, ink = theme.BUTTON_OFF, theme.TEXT_OFF
        elif self.kind == "primary" or (self.toggle and self.active):
            fill = theme.PRIMARY_HOVER if hover else theme.PRIMARY
            ink = (255, 255, 255)
        else:
            fill = theme.BUTTON_DOWN if self._pressed else (theme.BUTTON_HOVER if hover else theme.BUTTON)
            ink = theme.INK
        pygame.draw.rect(surface, fill, self.box, border_radius=8)
        text = theme.fit_text(fonts.bold(), self.label, self.box.w - 10)
        img = fonts.bold().render(text, True, ink)
        surface.blit(img, img.get_rect(center=self.box.center))


class Dropdown:
    ROW_H = 26

    def __init__(self, box: Box, options: Sequence[Option], value: str,
                 on_change: Callable[[str], None]) -> None:
        self.box, self.on_change = box, on_change
        self.options: List[Option] = list(options)
        self.value = value
        self.enabled = True
        self.open = False

    def set_options(self, options: Sequence[Option], value: Optional[str] = None) -> None:
        self.options = list(options)
        keys = [k for k, _ in self.options]
        if value in keys:
            self.value = value
        elif self.value not in keys and keys:
            self.value = keys[0]

    @property
    def text(self) -> str:
        return dict(self.options).get(self.value, "")

    def popup_box(self) -> Box:
        return Box(self.box.x, self.box.bottom + 2, self.box.w,
                   self.ROW_H * len(self.options) + 8)

    def option_box(self, i: int) -> Box:
        p = self.popup_box()
        return Box(p.x + 4, p.y + 4 + i * self.ROW_H, p.w - 8, self.ROW_H)

    def handle(self, event) -> bool:
        if not self.enabled:
            self.open = False
            return False
        if not _left_click(event):
            return False
        if self.open:
            for i, (key, _) in enumerate(self.options):
                if self.option_box(i).contains(event.pos):
                    self.open = False
                    if key != self.value:
                        self.value = key
                        self.on_change(key)
                    return True
            self.open = False
            return self.box.contains(event.pos)      # a click on the box just closes it
        if self.box.contains(event.pos):
            self.open = True
            return True
        return False

    def draw(self, surface, fonts, mouse) -> None:
        hover = self.enabled and self.box.contains(mouse)
        fill = theme.BUTTON_OFF if not self.enabled else (theme.BUTTON_HOVER if hover else theme.CARD)
        pygame.draw.rect(surface, fill, self.box, border_radius=7)
        pygame.draw.rect(surface, theme.LINE, self.box, width=1, border_radius=7)
        ink = theme.INK if self.enabled else theme.TEXT_OFF
        text = theme.fit_text(fonts.body(), self.text, self.box.w - 34)
        surface.blit(fonts.body().render(text, True, ink),
                     (self.box.x + 10, self.box.y + (self.box.h - 16) // 2 - 1))
        cx, cy = self.box.right - 16, self.box.y + self.box.h // 2
        pygame.draw.polygon(surface, ink, [(cx - 5, cy - 2), (cx + 5, cy - 2), (cx, cy + 4)])

    def draw_popup(self, surface, fonts, mouse) -> None:
        if not self.open:
            return
        p = self.popup_box()
        pygame.draw.rect(surface, theme.CARD, p, border_radius=7)
        pygame.draw.rect(surface, theme.PRIMARY, p, width=1, border_radius=7)
        for i, (key, text) in enumerate(self.options):
            ob = self.option_box(i)
            if ob.contains(mouse):
                pygame.draw.rect(surface, theme.SELECT_TINT, ob, border_radius=5)
            ink = theme.PRIMARY if key == self.value else theme.INK
            surface.blit(fonts.body().render(theme.fit_text(fonts.body(), text, ob.w - 14), True, ink),
                         (ob.x + 8, ob.y + 4))


class Slider:
    def __init__(self, box: Box, lo: float, hi: float, value: float,
                 on_change: Callable[[float], None], log: bool = False,
                 integer: bool = False) -> None:
        self.box, self.lo, self.hi = box, lo, hi
        self.value = value
        self.on_change, self.log, self.integer = on_change, log, integer
        self.enabled = True
        self.dragging = False

    # value <-> position along the track (0..1)
    def fraction(self) -> float:
        span = self.hi - self.lo
        if span <= 0:
            return 0.0
        if self.log:
            return math.log(self.value / self.lo) / math.log(self.hi / self.lo)
        return (self.value - self.lo) / span

    def value_at(self, x: int) -> float:
        t = min(1.0, max(0.0, (x - self.box.x) / max(1, self.box.w)))
        v = self.lo * (self.hi / self.lo) ** t if self.log else self.lo + (self.hi - self.lo) * t
        return round(v) if self.integer else v

    def set_range(self, lo: float, hi: float) -> None:
        self.lo, self.hi = lo, hi
        self.value = min(max(self.value, lo), hi)

    def set_value(self, value: float) -> None:
        """Move the knob without calling the handler (used while playing)."""
        if not self.dragging:
            self.value = min(max(value, self.lo), self.hi)

    def handle(self, event) -> bool:
        if not self.enabled:
            self.dragging = False
            return False
        if _left_click(event) and self.box.inflate(0, 16).contains(event.pos):
            self.dragging = True
            self._move(event.pos[0])
            return True
        if event.type == pygame.MOUSEMOTION and self.dragging:
            self._move(event.pos[0])
            return True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self.dragging:
            self.dragging = False
            return True
        return False

    def _move(self, x: int) -> None:
        v = self.value_at(x)
        if v != self.value:
            self.value = v
            self.on_change(v)

    def draw(self, surface, fonts, mouse) -> None:
        cy = self.box.y + self.box.h // 2
        track = (self.box.x, cy - 3, self.box.w, 6)
        pygame.draw.rect(surface, theme.LINE, track, border_radius=3)
        x = self.box.x + int(self.fraction() * self.box.w) if self.hi > self.lo else self.box.x
        color = theme.PRIMARY if self.enabled else theme.TEXT_OFF
        if self.enabled and x > self.box.x + 1:
            pygame.draw.rect(surface, color, (self.box.x, cy - 3, x - self.box.x, 6), border_radius=3)
        pygame.draw.circle(surface, color, (x, cy), 9)
        pygame.draw.circle(surface, (255, 255, 255), (x, cy), 4)


# --------------------------------------------------------------------------- #
# the panel
# --------------------------------------------------------------------------- #

class ControlPanel:
    X = theme.PANEL_X
    COL_A, COL_B, COL_W = X, X + 256, 244
    COMPARE_BOX = Box(X, 494, theme.PANEL_W, 92)

    def __init__(self, handlers: Dict[str, Callable], *, algorithms: Sequence[Option],
                 strategies: Sequence[Option], heuristics: Sequence[Option],
                 limits: Sequence[Option], sizes: Sequence[Option],
                 difficulties: Sequence[Option], initial: Dict[str, str]) -> None:
        h = handlers
        A, B, W = self.COL_A, self.COL_B, self.COL_W
        self.dropdowns: Dict[str, Dropdown] = {
            "algorithm": Dropdown(Box(A, 62, W, 28), algorithms, initial["algorithm"], h["algorithm"]),
            "strategy": Dropdown(Box(B, 62, W, 28), strategies, initial["strategy"], h["strategy"]),
            "heuristic": Dropdown(Box(A, 116, W, 28), heuristics, initial["heuristic"], h["heuristic"]),
            "limit": Dropdown(Box(B, 116, W, 28), limits, initial["limit"], h["limit"]),
            "size": Dropdown(Box(A, 194, 116, 28), sizes, initial["size"], h["size"]),
            "difficulty": Dropdown(Box(A + 128, 194, 116, 28), difficulties, initial["difficulty"], h["difficulty"]),
        }
        bx, y, gap = self.X, 278, 6
        self.buttons: Dict[str, Button] = {
            "new_puzzle": Button(Box(B, 194, W, 28), "New puzzle", h["new_puzzle"]),
            "compare": Button(Box(A, 412, W, 32), "Compare strategies", h["compare"]),
            "pencil": Button(Box(B, 412, W, 32), "Pencil marks", h["pencil"], toggle=True),
            "human": Button(Box(A, 452, W, 32), "Play it yourself", h["human"], toggle=True),
            "hint": Button(Box(B, 452, W, 32), "Hint", h["hint"]),
        }
        for name, label, width, kind in (
                ("solve", "Solve", 92, "primary"), ("play", "Play", 92, "normal"),
                ("back", "< Back", 72, "normal"), ("step", "Step >", 72, "normal"),
                ("end", "End", 62, "normal"), ("reset", "Reset", 72, "normal")):
            self.buttons[name] = Button(Box(bx, y, width, 34), label, h[name], kind)
            bx += width + gap
        self.speed = Slider(Box(A + 62, 330, 340, 18), 1, 1000, float(initial["speed"]),
                            h["speed"], log=True)
        self.scrub = Slider(Box(A + 62, 362, 340, 18), 0, 1, 0, h["scrub"], integer=True)

    # -- events ----------------------------------------------------------
    def _all_widgets(self):
        return [*self.dropdowns.values(), *self.buttons.values(), self.speed, self.scrub]

    def handle_event(self, event) -> bool:
        # an open dropdown owns the mouse until it closes
        for dd in self.dropdowns.values():
            if dd.open:
                consumed = dd.handle(event)
                if not dd.open:
                    return consumed
                return True
        for widget in self._all_widgets():
            if widget.handle(event):
                if isinstance(widget, Dropdown) and widget.open:
                    for other in self.dropdowns.values():
                        if other is not widget:
                            other.open = False
                return True
        return False

    def close_dropdowns(self) -> bool:
        was_open = any(d.open for d in self.dropdowns.values())
        for d in self.dropdowns.values():
            d.open = False
        return was_open

    # -- drawing ---------------------------------------------------------
    def draw(self, surface, fonts, mouse) -> None:
        tiny, A, B = fonts.tiny(), self.COL_A, self.COL_B
        for text, y in (("SOLVER", 24), ("PUZZLE", 156), ("RUN", 258), ("TOOLS", 392)):
            surface.blit(fonts.get(18, True).render(text, True, theme.PRIMARY), (self.X, y))
            pygame.draw.line(surface, theme.LINE, (self.X + 74, y + 9),
                             (self.X + theme.PANEL_W, y + 9))
        for label, x, y in (("Algorithm", A, 44), ("Cell strategy", B, 44),
                            ("Heuristic (Greedy, A*)", A, 98), ("Node limit", B, 98),
                            ("Board size", A, 176), ("Difficulty", A + 128, 176)):
            surface.blit(tiny.render(label, True, theme.MUTED), (x, y))
        surface.blit(tiny.render("Speed", True, theme.MUTED), (A, 332))
        surface.blit(tiny.render("Event", True, theme.MUTED), (A, 364))
        for button in self.buttons.values():
            button.draw(surface, fonts, mouse)
        self.speed.draw(surface, fonts, mouse)
        self.scrub.draw(surface, fonts, mouse)
        for dd in self.dropdowns.values():
            if not dd.open:
                dd.draw(surface, fonts, mouse)
        # an open dropdown is drawn later by draw_popups, above everything

    def draw_values(self, surface, fonts, speed_text: str, scrub_text: str) -> None:
        small = fonts.small()
        surface.blit(small.render(speed_text, True, theme.INK), (self.COL_A + 62 + 352, 330))
        surface.blit(small.render(scrub_text, True, theme.INK), (self.COL_A + 62 + 352, 362))

    def draw_popups(self, surface, fonts, mouse) -> None:
        for dd in self.dropdowns.values():
            if dd.open:
                dd.draw(surface, fonts, mouse)
                dd.draw_popup(surface, fonts, mouse)
