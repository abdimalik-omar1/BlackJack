'''
SakuraJack - animated pixel-art background (custom widget, Lecture 6).

The scene is drawn into a small image (144 pixels high) and then scaled up without smoothing,
which gives the chunky pixel-art look. Its width follows the window's shape, so nothing is
stretched: the fountain stays on the left, the house on the right, Mount Fuji in the middle.

Animated parts (a QTimer calls step() about 30 times a second):
    falling sakura petals, swaying trees, drifting clouds, sliding shoji doors,
    the shishi-odoshi bamboo fountain (water fills the tube, it tips, pours and swings back),
    twinkling stars, lanterns and fireflies at night.
'''

import math
import random

from PyQt6.QtCore import QPointF, QRect, QTimer, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import QWidget

H = 144                    # height of the low-resolution scene in "pixels"
FPS = 30
GROUND = 112               # y of the ground line

# Colours for each theme. Each value is a hex colour or a list of them (sky bands top to bottom).
PALETTES = {
    "day": {"sky": ["#7FB7E0", "#9CCBEA", "#BFE0F1", "#F6DDE6", "#FBD3C9"],
            "mount": "#6E7DB6", "mount_dark": "#5A68A0", "snow": "#F5F7FF", "hill_far": "#8DB79A",
            "hill_near": "#6FA07E", "grass": "#78A85E", "grass_dark": "#63914D", "path": "#C9B79C",
            "interior": "#E3B978", "cloud": "#FFFFFF", "water": "#6FC3EA", "water_dark": "#3E8FC0"},
    "night": {"sky": ["#0A0F26", "#121A3D", "#1D2453", "#2C2F66", "#43397A"],
              "mount": "#2F3768", "mount_dark": "#262C57", "snow": "#B9C2E8", "hill_far": "#24384A",
              "hill_near": "#1C2E3C", "grass": "#21402E", "grass_dark": "#193324", "path": "#5E5647",
              "interior": "#FFCF6E", "cloud": "#5A5F8C", "water": "#3A6E9E", "water_dark": "#244C73"},
}
PETAL_COLOURS = ["#F7B6C8", "#F49AB4", "#FFD3DF", "#EE86A4"]
BLOSSOM = ["#E77F9E", "#F29AB4", "#F7B9CB", "#FCD5E0"]     # dark to light canopy shades
WOOD, WOOD_DARK, ROOF, ROOF_LIGHT = "#6B4630", "#45291C", "#383F51", "#4F5870"
SHOJI, SHOJI_LINE = "#F4ECD8", "#B9997A"
BAMBOO, BAMBOO_DARK, BAMBOO_LIGHT = "#8CBF4E", "#5E8C2F", "#B8DE7A"
STONE, STONE_DARK = "#9C9C9C", "#6E6E6E"


class SakuraScene(QWidget):
    '''Animated background. State:
        t             seconds since start (drives sway, drifting and twinkling)
        petals        list of [x, y, x_speed, y_speed, sway_phase, colour]
        splash        water drops poured by the bamboo tube: [x, y, x_speed, y_speed, life]
        door, door_target   how far the shoji doors are open (0 closed, 1 open) and where they are heading
        tube_angle, tube_fill, tube_state   the shishi-odoshi: angle in degrees, water level 0-1, "fill" / "tip" / "back"
        glow          extra lantern brightness after a win, fades back to 0'''

    def __init__(self, parent=None):
        '''Starts the animation timer. :param parent: optional parent widget'''
        super().__init__(parent)
        self.night = False
        self.reduce_motion = False
        self.t = 0.0
        self.petals = []
        self.splash = []
        self.ripples = []                 # [radius, life] rings in the stone basin
        self.door = 0.0
        self.door_target = 1.0
        self.tube_angle = 28.0
        self.tube_fill = 0.0
        self.tube_state = "fill"
        self.glow = 0.0
        self.stars = [(random.random(), random.random() * 0.45, random.random() * 6.28) for _ in range(70)]
        self.fireflies = [(random.random(), random.uniform(GROUND - 14, GROUND + 4), random.random() * 6.28)
                          for _ in range(14)]
        self.setMinimumSize(320, 200)
        self.timer = QTimer(self)
        self.timer.setInterval(1000 // FPS)
        self.timer.timeout.connect(self.step)
        self.timer.start()

    # ---- called by the main window ----
    def set_night(self, night):
        '''Switches between the day and night palettes. :param night: True for night'''
        self.night = night
        self.update()

    def set_reduce_motion(self, reduce):
        '''Accessibility: stops all movement (the scene becomes a still picture).
        :param reduce: True to stop the animation'''
        self.reduce_motion = reduce
        if reduce:
            self.timer.stop()
            self.door = self.door_target
            self.petals = []
            self.splash = []
        else:
            self.timer.start()
        self.update()

    def set_doors(self, open_doors):
        '''Slides the shoji doors open or shut. :param open_doors: True to open'''
        self.door_target = 1.0 if open_doors else 0.0
        if self.reduce_motion:
            self.door = self.door_target
            self.update()

    def celebrate(self):
        '''Win reward: a burst of petals and bright lanterns for a few seconds.'''
        self.glow = 1.0
        if self.reduce_motion:
            self.update()
            return
        width = self.scene_width()
        for _ in range(90):
            self.petals.append([random.uniform(0, width), random.uniform(-40, 10), random.uniform(-14, 14),
                                random.uniform(10, 26), random.random() * 6.28, random.choice(PETAL_COLOURS)])

    # ---- animation ----
    def scene_width(self):
        '''Width of the low-resolution scene, chosen so pixels stay square. :return: int'''
        return max(200, round(H * self.width() / max(self.height(), 1)))

    def step(self):
        '''Advances every animated part by one frame, then repaints.'''
        dt = 1 / FPS
        self.t += dt
        width = self.scene_width()
        # petals: keep about 45 falling, drifting sideways in a gentle wave
        while len(self.petals) < 45:
            self.petals.append([random.uniform(-10, width), random.uniform(-H, -2), random.uniform(3, 9),
                                random.uniform(7, 14), random.random() * 6.28, random.choice(PETAL_COLOURS)])
        for petal in self.petals:
            petal[0] += (petal[2] + math.sin(self.t * 2 + petal[4]) * 6) * dt
            petal[1] += petal[3] * dt
        self.petals = [p for p in self.petals if p[1] < H + 2 and p[0] < width + 10]
        # doors ease towards their target
        self.door += (self.door_target - self.door) * 0.12
        # shishi-odoshi state machine
        if self.tube_state == "fill":
            self.tube_fill = min(1.0, self.tube_fill + dt / 3.2)
            if self.tube_fill >= 1.0:
                self.tube_state = "tip"
        elif self.tube_state == "tip":
            self.tube_angle -= 140 * dt
            if self.tube_angle <= -24:
                self.tube_angle = -24
                self.tube_state = "back"
                self.pour()
        elif self.tube_state == "back":
            self.tube_angle += 90 * dt
            if self.tube_angle >= 28:
                self.tube_angle = 28
                self.tube_state = "fill"
        for drop in self.splash:
            drop[0] += drop[2] * dt
            drop[1] += drop[3] * dt
            drop[3] += 160 * dt
            drop[4] -= dt
        self.splash = [d for d in self.splash if d[4] > 0 and d[1] < 124]
        for ring in self.ripples:
            ring[0] += 10 * dt
            ring[1] -= dt
        self.ripples = [r for r in self.ripples if r[1] > 0]
        self.glow = max(0.0, self.glow - dt / 4)
        self.update()

    def pour(self):
        '''The full tube empties into the basin: a spray of drops and a ripple.'''
        mouth = self.tube_ends()[0]
        for _ in range(18):
            self.splash.append([mouth.x(), mouth.y(), random.uniform(-12, 6), random.uniform(0, 30),
                                random.uniform(0.4, 0.8)])
        self.ripples.append([1.0, 1.2])
        self.tube_fill = 0.0

    def tube_ends(self):
        '''Positions of the bamboo tube's mouth (left) and back end (right). :return: (QPointF, QPointF)'''
        pivot, half = QPointF(27, 108), 11
        a = math.radians(self.tube_angle)
        return (QPointF(pivot.x() - half * math.cos(a), pivot.y() - half * math.sin(a)),
                QPointF(pivot.x() + half * math.cos(a), pivot.y() + half * math.sin(a)))

    # ---- painting ----
    def paintEvent(self, event):
        '''Draws the scene at low resolution, then scales it up with no smoothing (pixel look).
        :param event: QPaintEvent (unused)'''
        width = self.scene_width()
        image = QImage(width, H, QImage.Format.Format_RGB32)
        p = QPainter(image)                    # no antialiasing: hard pixel edges
        pal = PALETTES["night" if self.night else "day"]
        self.draw_sky(p, width, pal)
        self.draw_mountains(p, width, pal)
        self.draw_ground(p, width, pal)
        self.draw_tree(p, 20, GROUND, 1.0, 0.0)
        self.draw_tree(p, int(width * 0.34), GROUND - 6, 0.7, 1.7)
        self.draw_tree(p, width - 10, GROUND, 0.85, 3.1)
        self.draw_house(p, width - 70, pal)
        self.draw_fountain(p, pal)
        self.draw_petals(p)
        if self.night:
            self.draw_fireflies(p, width)
        p.end()
        screen = QPainter(self)
        screen.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        screen.drawImage(self.rect(), image)

    def draw_sky(self, p, width, pal):
        '''Sky in colour bands with a checker-pattern dither between them, plus sun or moon and stars / clouds.'''
        bands = pal["sky"]
        band_h = 84 // len(bands)
        for i, colour in enumerate(bands):
            p.fillRect(0, i * band_h, width, band_h + 1, QColor(colour))
            if i + 1 < len(bands):                                    # dither row into the next band
                next_colour = QColor(bands[i + 1])
                y = (i + 1) * band_h - 1
                for x in range(i % 2, width, 2):
                    p.fillRect(x, y, 1, 1, next_colour)
        p.fillRect(0, len(bands) * band_h, width, H, QColor(bands[-1]))
        if self.night:
            for sx, sy, phase in self.stars:
                if math.sin(self.t * 2 + phase) > -0.3:
                    p.fillRect(int(sx * width), int(sy * H), 1, 1, QColor("#FFF6D8"))
            self.disc(p, int(width * 0.16), 22, 8, "#F4EBC8")
            p.fillRect(int(width * 0.16) - 3, 19, 2, 2, QColor("#DCD2AC"))       # moon craters
            p.fillRect(int(width * 0.16) + 2, 24, 2, 1, QColor("#DCD2AC"))
        else:
            self.disc(p, int(width * 0.16), 22, 9, "#FFF1C1")
            self.disc(p, int(width * 0.16), 22, 7, "#FFE38A")
        for i, (speed, y, size) in enumerate([(2.0, 16, 1.0), (1.2, 30, 0.8), (2.6, 10, 0.6)]):
            x = (i * 97 + self.t * speed) % (width + 50) - 40
            self.cloud(p, int(x), y, size, pal["cloud"])

    def disc(self, p, cx, cy, r, colour):
        '''Filled pixel circle. :param cx, cy: centre   :param r: radius   :param colour: hex colour'''
        for dy in range(-r, r + 1):
            half = int(math.sqrt(r * r - dy * dy))
            p.fillRect(cx - half, cy + dy, 2 * half + 1, 1, QColor(colour))

    def cloud(self, p, x, y, size, colour):
        '''Puffy pixel cloud made of three circles and a flat base. :param size: scale 0-1'''
        r = max(2, int(5 * size))
        for dx, dr in ((0, 0), (r + 1, 2), (2 * r + 3, 0)):
            self.disc(p, x + dx, y, r + dr // 2, colour)
        p.fillRect(x - r, y, 3 * r + 4 + r, r + 1, QColor(colour))

    def draw_mountains(self, p, width, pal):
        '''Mount Fuji with a jagged snow cap, then two layers of rolling hills.'''
        peak_x, peak_y, base_y = width // 2, 34, 100
        for y in range(peak_y, base_y):
            half = int((y - peak_y) * 1.35) + 3
            p.fillRect(peak_x - half, y, 2 * half, 1, QColor(pal["mount"]))
            p.fillRect(peak_x, y, half, 1, QColor(pal["mount_dark"]))        # shaded right side
        for dx in range(-17, 18):                                             # snow cap with uneven drips
            top = peak_y + max(0, math.ceil((abs(dx) - 2) / 1.35))
            drip_end = peak_y + 9 + (dx * 7) % 5 + (3 if dx % 4 == 0 else 0)
            if drip_end > top:
                p.fillRect(peak_x + dx, top, 1, drip_end - top, QColor(pal["snow"]))
        for colour, base, amp, freq, shift in ((pal["hill_far"], 96, 6, 0.045, 1.0),
                                               (pal["hill_near"], 104, 5, 0.07, 2.5)):
            for x in range(width):
                top = int(base - amp * (1 + math.sin(x * freq + shift)) / 2)
                p.fillRect(x, top, 1, GROUND - top, QColor(colour))

    def draw_ground(self, p, width, pal):
        '''Grass with darker tufts and a stone path leading to the house.'''
        p.fillRect(0, GROUND, width, H - GROUND, QColor(pal["grass"]))
        for x in range(0, width, 5):
            p.fillRect(x + (x // 5) % 3, GROUND + 3 + (x * 7) % 20, 2, 1, QColor(pal["grass_dark"]))
        for i in range(6):
            x = width - 76 - i * 14 + (i % 2) * 3
            p.fillRect(x, GROUND + 6 + i * 4, 9, 3, QColor(pal["path"]))

    def draw_tree(self, p, x, ground, scale, seed):
        '''Cherry tree: dark trunk and branches, a pink canopy that sways a little.
        :param x: trunk position   :param ground: y of the trunk's base   :param scale: size   :param seed: sway offset'''
        trunk_h = int(30 * scale)
        p.fillRect(x - 2, ground - trunk_h, 4, trunk_h, QColor(WOOD_DARK))
        p.fillRect(x - 1, ground - trunk_h, 1, trunk_h, QColor(WOOD))
        sway = 0 if self.reduce_motion else round(math.sin(self.t * 0.9 + seed) * 1.2)
        top = ground - trunk_h
        p.setPen(QPen(QColor(WOOD_DARK), 1))
        p.drawLine(x, top + 6, x - int(9 * scale), top - 2)
        p.drawLine(x, top + 4, x + int(10 * scale), top - 3)
        blobs = [(-10, -6, 9), (0, -12, 11), (10, -6, 9), (-5, -2, 8), (6, -1, 8), (-15, 0, 6), (15, 1, 6)]
        for shade, grow in ((0, 1), (1, 0), (2, -2), (3, -5)):
            for bx, by, r in blobs:
                radius = int((r + grow) * scale)
                if radius > 0:
                    self.disc(p, x + int(bx * scale) + sway, top + int(by * scale) - (shade - 1),
                              radius, BLOSSOM[shade])

    def draw_house(self, p, x0, pal):
        '''Traditional house: stone base, wooden veranda and posts, sliding shoji doors over a lit
        room, a tiled roof with upturned eaves, and a red paper lantern.
        :param x0: left edge of the house'''
        width = 60
        p.fillRect(x0 - 2, GROUND - 6, width + 4, 6, QColor(STONE))                  # stone base
        p.fillRect(x0 - 2, GROUND - 6, width + 4, 1, QColor(STONE_DARK))
        p.fillRect(x0 - 4, GROUND - 10, width + 8, 4, QColor(WOOD))                  # veranda
        p.fillRect(x0 - 4, GROUND - 7, width + 8, 1, QColor(WOOD_DARK))
        top, bottom = GROUND - 38, GROUND - 10
        p.fillRect(x0, top, width, bottom - top, QColor(pal["interior"]))            # lit room
        p.fillRect(x0, bottom - 4, width, 4, QColor("#C7B27A"))                       # tatami floor
        lamp = QColor("#FFE6A8") if (self.night or self.glow > 0) else QColor("#F3D296")
        p.fillRect(x0 + width // 2 - 2, top + 6, 4, 6, lamp)                          # paper lamp inside
        bay = 20
        for b in range(3):                                                            # three bays of sliding doors
            bx = x0 + b * bay
            slide = int(round(self.door * 8))
            for side, start in ((-1, bx + 1), (1, bx + bay // 2)):
                panel_x = start + side * slide
                left, right = max(panel_x, bx + 1), min(panel_x + bay // 2 - 1, bx + bay - 1)
                if right > left:
                    p.fillRect(left, top + 1, right - left, bottom - top - 1, QColor(SHOJI))
                    for gx in range(panel_x + 3, panel_x + bay // 2 - 1, 3):
                        if left <= gx < right:
                            p.fillRect(gx, top + 1, 1, bottom - top - 1, QColor(SHOJI_LINE))
                    for gy in range(top + 4, bottom, 5):
                        p.fillRect(left, gy, right - left, 1, QColor(SHOJI_LINE))
        for post in range(4):
            p.fillRect(x0 + post * bay - 1, top - 1, 2, bottom - top + 1, QColor(WOOD_DARK))
        p.fillRect(x0 - 1, top - 2, width + 2, 2, QColor(WOOD_DARK))
        # roof: layered tiles, wider at the bottom, with upturned ends
        for row in range(12):
            y = top - 3 - row
            inset = row * 3 // 2 - 6
            p.fillRect(x0 + inset, y, width - 2 * inset, 1, QColor(ROOF if row % 3 else ROOF_LIGHT))
        p.fillRect(x0 - 8, top - 4, 3, 1, QColor(ROOF))
        p.fillRect(x0 - 9, top - 5, 2, 1, QColor(ROOF))
        p.fillRect(x0 + width + 5, top - 4, 3, 1, QColor(ROOF))
        p.fillRect(x0 + width + 7, top - 5, 2, 1, QColor(ROOF))
        p.fillRect(x0 + 10, top - 15, width - 20, 2, QColor(ROOF_LIGHT))             # ridge
        # red lantern hanging from the eave, glowing at night or after a win
        lx, ly = x0 - 4, top + 2
        if self.night or self.glow > 0:
            for r, alpha in ((9, 50), (6, 90)):
                glow = QColor("#FFB347")
                glow.setAlpha(int(alpha * max(0.6, self.glow) if not self.night else alpha))
                p.setBrush(glow)
                p.setPen(Qt.PenStyle.NoPen)
                p.drawEllipse(QRect(lx - r + 2, ly + 4 - r, 2 * r, 2 * r))
        p.fillRect(lx + 1, ly - 2, 1, 2, QColor(WOOD_DARK))
        p.fillRect(lx - 1, ly, 5, 8, QColor("#D23C33"))
        p.fillRect(lx - 1, ly + 2, 5, 1, QColor("#A92A24"))
        p.fillRect(lx - 1, ly + 5, 5, 1, QColor("#A92A24"))
        p.fillRect(lx, ly, 3, 8, QColor("#E2574C"))
        p.fillRect(lx, ly - 1, 3, 1, QColor("#2A1A12"))
        p.fillRect(lx, ly + 8, 3, 1, QColor("#2A1A12"))

    def draw_fountain(self, p, pal):
        '''Shishi-odoshi: bamboo pipe, a falling stream, the pivoting tube and the stone basin it pours into.'''
        # stone basin with water and ripples
        p.fillRect(5, 118, 30, 9, QColor(STONE))
        p.fillRect(5, 126, 30, 2, QColor(STONE_DARK))
        p.fillRect(8, 118, 24, 3, QColor(pal["water"]))
        p.fillRect(8, 120, 24, 1, QColor(pal["water_dark"]))
        for radius, life in self.ripples:
            r = int(radius)
            ring = QColor("#D8F1FF")
            p.fillRect(18 - r, 118, 1, 1, ring)
            p.fillRect(18 + r, 118, 1, 1, ring)
        # bamboo pipe (kakehi) coming in from the left, on a post
        p.fillRect(0, 92, 16, 3, QColor(BAMBOO))
        p.fillRect(0, 92, 16, 1, QColor(BAMBOO_LIGHT))
        for ring_x in (4, 11):
            p.fillRect(ring_x, 92, 1, 3, QColor(BAMBOO_DARK))
        p.fillRect(2, 95, 2, GROUND - 95, QColor(BAMBOO_DARK))
        # water stream falling from the pipe into the tube's mouth (moving dashes)
        mouth = self.tube_ends()[0]
        stream_bottom = int(mouth.y()) - 1 if self.tube_state == "fill" else 117
        for y in range(95, stream_bottom):
            if (y + int(self.t * 30)) % 3 != 0:
                p.fillRect(15, y, 1, 1, QColor(pal["water"]))
        # support posts and the pivoting tube
        p.fillRect(25, 106, 1, GROUND - 106, QColor(BAMBOO_DARK))
        p.fillRect(29, 106, 1, GROUND - 106, QColor(BAMBOO_DARK))
        front, back = self.tube_ends()
        p.setPen(QPen(QColor(BAMBOO), 3))
        p.drawLine(front, back)
        p.setPen(QPen(QColor(BAMBOO_LIGHT), 1))
        p.drawLine(front + QPointF(0, -1), back + QPointF(0, -1))
        if self.tube_fill > 0.15 and self.tube_state == "fill":
            p.fillRect(int(front.x()), int(front.y()) - 1, 2, 2, QColor(pal["water"]))
        p.fillRect(int(back.x()) - 2, GROUND - 3, 5, 3, QColor(STONE_DARK))             # stone it knocks on
        for x, y, _, _, _ in self.splash:
            p.fillRect(int(x), int(y), 1, 1, QColor("#BFE6FA"))

    def draw_petals(self, p):
        '''Each falling petal is one or two pixels.'''
        for x, y, _, _, phase, colour in self.petals:
            p.fillRect(int(x), int(y), 2 if math.sin(phase + self.t) > 0 else 1, 1, QColor(colour))

    def draw_fireflies(self, p, width):
        '''Blinking yellow dots near the ground at night.'''
        for fx, fy, phase in self.fireflies:
            if math.sin(self.t * 1.7 + phase) > 0.2:
                x = int(fx * width + math.sin(self.t * 0.6 + phase) * 6)
                p.fillRect(x, int(fy), 1, 1, QColor("#F9F38A"))