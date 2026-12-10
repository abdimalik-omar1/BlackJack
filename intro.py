'''
SakuraJack - intro screen (custom widget, Lecture 6).

Two large shoji doors cover the window with a welcome panel and the rules in front.
Begin (or Enter) hides the panel and slides the doors apart to reveal the game table.
The doors are drawn small and scaled up without smoothing so they match the pixel scene.
'''

from PyQt6.QtCore import QAbstractAnimation, QEasingCurve, Qt, QVariantAnimation
from PyQt6.QtGui import QColor, QImage, QPainter
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from widgets import PixelLogo

H = 144                                    # low-resolution height, same as the scene
COLOURS = {"day": {"paper": "#F4ECD8", "paper_shade": "#E6DAC0", "frame": "#4A3022", "frame_light": "#6B4630",
                   "lattice": "#A8865F"},
           "night": {"paper": "#F3D9A4", "paper_shade": "#E5C58A", "frame": "#2A1A12", "frame_light": "#4A3022",
                     "lattice": "#9C7445"}}   # at night the paper glows warm, lit from behind

RULES = ("1.  Get closer to 21 than the dealer (親) without going over.\n"
         "2.  2-10 = their number   ·   J 侍, Q 姫, K 殿 = 10   ·   Ace = 1 or 11\n"
         "3.  Hit (H) takes a card   ·   Stand (S) keeps your hand.\n"
         "4.  The dealer then draws until reaching 17 or more.\n"
         "5.  Higher total wins. The same total is a push (tie).")


class IntroScreen(QWidget):
    '''Welcome overlay.
        opening     0 = doors closed, 1 = fully open (animated)
        night       True to draw the night colours
        on_done     function called once the doors have opened
        on_open     function called the moment they start to open (the fountain sound)'''

    def __init__(self, parent, on_done, on_open=None):
        ''':param parent: the widget it covers (the scene)   :param on_done: function to call after the doors open
        :param on_open: optional function to call as they start opening'''
        super().__init__(parent)
        self.opening = 0.0
        self.night = False
        self.on_done = on_done
        self.on_open = on_open
        self.reduce_motion = False
        self.animation = None
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        layout = QVBoxLayout(self)
        layout.addStretch(1)
        row = QHBoxLayout()
        row.addStretch(1)
        self.panel = self.make_panel()
        row.addWidget(self.panel)
        row.addStretch(1)
        layout.addLayout(row)
        layout.addStretch(1)

    def make_panel(self):
        '''Centre panel: logo, welcome line, rules and the Begin button. :return: QFrame'''
        panel = QFrame()
        panel.setObjectName("introPanel")
        panel.setMaximumWidth(720)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(36, 22, 36, 24)
        layout.setSpacing(12)
        logo_row = QHBoxLayout()
        logo_row.addStretch(1)
        logo_row.addWidget(PixelLogo())
        logo_row.addStretch(1)
        welcome = QLabel("Welcome to the house  ·  ようこそ")
        welcome.setObjectName("introTitle")
        welcome.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading = QLabel("How to play")
        heading.setObjectName("introHeading")
        rules = QLabel(RULES)
        rules.setObjectName("rules")
        rules.setWordWrap(True)
        self.begin_button = QPushButton("Begin  ·  始める   (Enter)")
        self.begin_button.setObjectName("begin")
        self.begin_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.begin_button.setToolTip("Open the doors and deal the first round")
        self.begin_button.clicked.connect(self.open_doors)
        keys = QLabel("Night mode: T   ·   Reduce motion: M   ·   Sound: V   ·   Help: F1")
        keys.setObjectName("introKeys")
        keys.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addLayout(logo_row)
        layout.addWidget(welcome)
        layout.addWidget(heading)
        layout.addWidget(rules)
        layout.addWidget(self.begin_button, 0, Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(keys)
        return panel

    # ---- showing and opening ----
    def start(self, night, reduce_motion):
        '''Shows the intro with the doors shut. :param night: night colours   :param reduce_motion: open without animating'''
        self.night = night
        self.reduce_motion = reduce_motion
        self.opening = 0.0
        self.setGeometry(self.parentWidget().rect())
        self.panel.show()
        self.raise_()
        self.show()
        self.begin_button.setFocus()

    def open_doors(self):
        '''Hides the panel, plays the fountain and slides the doors apart; calls on_done when open.'''
        if self.animation is not None and self.animation.state() == QAbstractAnimation.State.Running:
            return
        self.panel.hide()
        if self.on_open:
            self.on_open()                     # the bamboo fountain is heard as the doors slide back
        if self.reduce_motion:
            self.finish()
            return
        self.animation = QVariantAnimation(self)
        self.animation.setStartValue(0.0)
        self.animation.setEndValue(1.0)
        self.animation.setDuration(1300)
        self.animation.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.animation.valueChanged.connect(self.set_opening)
        self.animation.finished.connect(self.finish)
        self.animation.start()

    def set_opening(self, value):
        '''Animation step. :param value: 0-1 how far open'''
        self.opening = value
        self.update()

    def finish(self):
        '''Doors fully open: remove the overlay and start the game.'''
        self.hide()
        self.on_done()

    def keyPressEvent(self, event):
        '''Enter, Return or Space also begins. :param event: QKeyEvent'''
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.open_doors()
        else:
            super().keyPressEvent(event)

    # ---- painting ----
    def paintEvent(self, event):
        '''Draws the two doors at low resolution (moved apart by self.opening) and scales them up.
        :param event: QPaintEvent (unused)'''
        width = max(200, round(H * self.width() / max(self.height(), 1)))
        image = QImage(width, H, QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.transparent)
        p = QPainter(image)
        half = width // 2
        shift = int(round(self.opening * (half + 2)))
        self.draw_door(p, -shift, half, mirrored=False)
        self.draw_door(p, half + shift, width - half, mirrored=True)
        p.end()
        screen = QPainter(self)
        screen.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        screen.drawImage(self.rect(), image)

    def draw_door(self, p, x0, width, mirrored):
        '''One shoji door: thick wooden frame, paper with a kumiko lattice, a recessed round handle.
        :param p: QPainter   :param x0: left edge   :param width: door width
        :param mirrored: True for the right-hand door (handle on its left side)'''
        c = COLOURS["night" if self.night else "day"]
        p.fillRect(x0, 0, width, H, QColor(c["frame"]))
        inner_x, inner_w = x0 + 5, width - 10
        p.fillRect(inner_x, 5, inner_w, H - 10, QColor(c["paper"]))
        for row in range(0, H, 2):                                     # faint paper texture
            p.fillRect(inner_x, row + 5, inner_w, 1, QColor(c["paper_shade"]) if row % 6 == 0 else QColor(c["paper"]))
        for gx in range(inner_x + 9, inner_x + inner_w, 10):          # lattice
            p.fillRect(gx, 5, 1, H - 10, QColor(c["lattice"]))
        for gy in range(17, H - 5, 14):
            p.fillRect(inner_x, gy, inner_w, 1, QColor(c["lattice"]))
        p.fillRect(inner_x, H // 2 + 20, inner_w, 2, QColor(c["frame_light"]))   # cross rail
        p.fillRect(x0, 0, width, 2, QColor(c["frame_light"]))
        p.fillRect(x0, H - 3, width, 3, QColor(c["frame_light"]))
        handle_x = x0 + 9 if mirrored else x0 + width - 13
        p.fillRect(handle_x, H // 2 - 4, 4, 8, QColor(c["frame_light"]))      # hikite (recessed handle)
        p.fillRect(handle_x + 1, H // 2 - 3, 2, 6, QColor(c["frame"]))
