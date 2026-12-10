'''
SakuraJack - custom painted widgets (Lecture 6): playing cards, the pixel logo and the result stamp.
'''

import math

from PyQt6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QVariantAnimation
from PyQt6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QWidget

RED_SUITS = ("♥", "♦")
SUIT_NAMES = {"♠": "Spades", "♥": "Hearts", "♦": "Diamonds", "♣": "Clubs"}
RANK_NAMES = {"A": "Ace", "J": "Jack", "Q": "Queen", "K": "King"}
KANJI = {"J": "侍", "Q": "姫", "K": "殿"}      # samurai, princess, lord - shown on the face cards


class CardWidget(QWidget):
    '''One playing card, painted by hand so it can animate.
        card        card string, e.g. "10♥"
        face_up     False shows the patterned back (the dealer's hidden card)
        drop        0-1 progress of the deal animation (the card drops in and fades in)
        flip        0-1 progress of the flip; the card narrows to nothing then widens on its new side'''

    def __init__(self, card, face_up=True, parent=None):
        ''':param card: card string   :param face_up: show the face (True) or the back   :param parent: parent widget'''
        super().__init__(parent)
        self.card = card
        self.face_up = face_up
        self.drop = 1.0
        self.flip = 1.0
        self.animation = None
        self.set_card_width(96)
        self.update_tooltip()

    def set_card_width(self, width):
        '''Resizes the card, keeping the real card shape (height = 1.4 x width). :param width: pixels'''
        self.setFixedSize(int(width), int(width * 1.4))

    def update_tooltip(self):
        '''Spells the card out ("Queen of Hearts") for anyone who finds the symbols hard to read.'''
        rank, suit = self.card[:-1], self.card[-1]
        self.setToolTip(f"{RANK_NAMES.get(rank, rank)} of {SUIT_NAMES[suit]}" if self.face_up else "Hidden card")

    def animate(self, attribute, duration, done=None):
        '''Runs a 0 -> 1 animation on one attribute (drop or flip).
        :param attribute: "drop" or "flip"   :param duration: milliseconds   :param done: optional function to call at the end'''
        self.animation = QVariantAnimation(self)
        self.animation.setStartValue(0.0)
        self.animation.setEndValue(1.0)
        self.animation.setDuration(duration)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.valueChanged.connect(lambda value: self.set_progress(attribute, value))
        if done:
            self.animation.finished.connect(done)
        self.animation.start()

    def set_progress(self, attribute, value):
        '''Stores an animation value and repaints. :param attribute: "drop" or "flip"   :param value: 0-1'''
        setattr(self, attribute, value)
        if attribute == "flip" and value >= 0.5 and not self.face_up:
            self.face_up = True                      # halfway through the flip the face appears
            self.update_tooltip()
        self.update()

    def deal(self, animated=True):
        '''Plays the "dealt onto the table" animation. :param animated: False shows the card at once'''
        if animated:
            self.drop = 0.0
            self.animate("drop", 380)

    def reveal(self, animated=True):
        '''Flips a face-down card to show its face. :param animated: False flips at once'''
        if self.face_up:
            return
        if animated:
            self.flip = 0.0
            self.animate("flip", 420)
        else:
            self.face_up = True
            self.update_tooltip()
            self.update()

    def paintEvent(self, event):
        '''Draws the card (face or back), moved / squashed by the running animation.
        :param event: QPaintEvent (unused)'''
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setOpacity(min(1.0, 0.2 + self.drop))
        w, h = self.width(), self.height()
        p.translate(w / 2, h / 2 - (1 - self.drop) * h * 0.25)
        p.scale(max(0.02, abs(math.cos(math.pi * self.flip))) if self.flip < 1 else 1.0, 1.0)
        rect = QRectF(-w / 2 + 2, -h / 2 + 3, w - 4, h - 6)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 70))                               # soft shadow
        p.drawRoundedRect(rect.translated(2, 3), w * 0.08, w * 0.08)
        if self.face_up:
            self.paint_face(p, rect)
        else:
            self.paint_back(p, rect)

    def paint_face(self, p, rect):
        '''Washi-paper card: red and gold frame, rank and suit in the corners, small sakura in the other corners.
        The centre shows the suit inside a brush circle (ensō); J / Q / K show a red hanko stamp with a kanji
        (侍 samurai, 姫 princess, 殿 lord), and the Ace a gold ensō.
        :param p: QPainter   :param rect: card area'''
        w = rect.width()
        rank, suit = self.card[:-1], self.card[-1]
        colour = QColor("#B3202A" if suit in RED_SUITS else "#1C1C24")   # dark red / near black: high contrast on washi
        p.setBrush(QColor("#FBF4E2"))
        p.setPen(QPen(QColor("#3B2A20"), 1.5))
        p.drawRoundedRect(rect, w * 0.08, w * 0.08)
        seed = sum(ord(ch) for ch in self.card)                           # same fibres every time for this card
        p.setPen(QPen(QColor(200, 180, 140, 70), 1))
        for i in range(14):                                                # washi paper fibres
            fx = rect.left() + ((seed * (i + 3) * 37) % 100) / 100 * w
            fy = rect.top() + ((seed * (i + 7) * 53) % 100) / 100 * rect.height()
            p.drawLine(QPointF(fx, fy), QPointF(fx + w * 0.08, fy + w * 0.02))
        frame = rect.adjusted(w * 0.05, w * 0.05, -w * 0.05, -w * 0.05)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor("#B3202A"), max(1.0, w * 0.018)))
        p.drawRoundedRect(frame, w * 0.05, w * 0.05)
        p.setPen(QPen(QColor("#D4AF37"), 1))
        p.drawRoundedRect(frame.adjusted(w * 0.025, w * 0.025, -w * 0.025, -w * 0.025), w * 0.04, w * 0.04)
        draw_sakura(p, QPointF(frame.right() - w * 0.11, frame.top() + w * 0.11), w * 0.07, "#F4B3C6", "#D4AF37")
        draw_sakura(p, QPointF(frame.left() + w * 0.11, frame.bottom() - w * 0.11), w * 0.07, "#F4B3C6", "#D4AF37")
        # corners: rank and suit, top-left and (upside down) bottom-right
        font = QFont("Georgia")
        font.setBold(True)
        corner = QRectF(rect.left() + w * 0.1, rect.top() + w * 0.07, w * 0.4, w * 0.3)
        p.setPen(colour)
        for upside_down in (False, True):
            p.save()
            if upside_down:
                p.rotate(180)
            font.setPixelSize(int(w * 0.22))
            p.setFont(font)
            p.drawText(corner, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, rank)
            font.setPixelSize(int(w * 0.18))
            p.setFont(font)
            p.drawText(corner.translated(0, w * 0.23), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, suit)
            p.restore()
        centre = rect.center()
        if rank in KANJI:
            self.paint_hanko(p, centre, w, KANJI[rank], suit, colour)
            return
        ring = QColor("#D4AF37") if rank == "A" else QColor(120, 100, 80, 90)
        p.setPen(QPen(ring, max(2.0, w * (0.05 if rank == "A" else 0.03)), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(QRectF(centre.x() - w * 0.3, centre.y() - w * 0.3, w * 0.6, w * 0.6), 100 * 16, 320 * 16)   # open brush circle
        font.setPixelSize(int(w * (0.42 if rank == "A" else 0.36)))
        p.setFont(font)
        p.setPen(colour)
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, suit)

    def paint_hanko(self, p, centre, w, kanji, suit, colour):
        '''Face card centre: a red square seal with the kanji in ivory, and the suit underneath.
        :param p: QPainter   :param centre: QPointF   :param w: card width   :param kanji: character
        :param suit: suit symbol   :param colour: suit colour'''
        size = w * 0.46
        seal = QRectF(centre.x() - size / 2, centre.y() - size / 2 - w * 0.08, size, size)
        p.setPen(QPen(QColor("#7E1018"), 2))
        p.setBrush(QColor("#B3202A"))
        p.drawRoundedRect(seal, w * 0.04, w * 0.04)
        p.setPen(QPen(QColor("#FBF4E2"), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(seal.adjusted(w * 0.03, w * 0.03, -w * 0.03, -w * 0.03), w * 0.03, w * 0.03)
        font = QFont("Hiragino Mincho ProN")
        font.setBold(True)
        font.setPixelSize(int(size * 0.68))
        p.setFont(font)
        p.drawText(seal, Qt.AlignmentFlag.AlignCenter, kanji)
        font = QFont("Georgia")
        font.setBold(True)
        font.setPixelSize(int(w * 0.2))
        p.setFont(font)
        p.setPen(colour)
        p.drawText(QRectF(seal.left(), seal.bottom() + w * 0.02, size, w * 0.24), Qt.AlignmentFlag.AlignCenter, suit)

    def paint_back(self, p, rect):
        '''Card back: deep red with a gold seigaiha (wave) pattern and a sakura emblem.
        :param p: QPainter   :param rect: card area'''
        w = rect.width()
        p.setBrush(QColor("#8E1B2E"))
        p.setPen(QPen(QColor("#3B0D16"), 1.5))
        p.drawRoundedRect(rect, w * 0.08, w * 0.08)
        inner = rect.adjusted(w * 0.07, w * 0.07, -w * 0.07, -w * 0.07)
        p.save()
        path = QPainterPath()
        path.addRoundedRect(inner, w * 0.05, w * 0.05)
        p.setClipPath(path)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(212, 175, 55, 150), 1))
        r = w * 0.12
        row = 0
        y = inner.top()
        while y < inner.bottom() + r:                                   # rows of overlapping half circles
            x = inner.left() - (r if row % 2 else 0)
            while x < inner.right() + r:
                for k in (1.0, 0.66, 0.33):
                    p.drawEllipse(QPointF(x, y), r * k, r * k)
                x += 2 * r
            y += r * 0.6
            row += 1
        p.restore()
        p.setPen(QPen(QColor("#D4AF37"), 1.2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(inner, w * 0.05, w * 0.05)
        draw_sakura(p, rect.center(), w * 0.17, "#F6C1CF", "#D4AF37")


def draw_sakura(p, centre, radius, petal, middle):
    '''Five-petal cherry blossom. :param p: QPainter   :param centre: QPointF   :param radius: size
    :param petal: petal colour   :param middle: centre colour'''
    p.save()
    p.translate(centre)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(petal))
    for i in range(5):
        p.save()
        p.rotate(i * 72)
        p.drawEllipse(QRectF(-radius * 0.38, -radius * 1.05, radius * 0.76, radius * 0.95))
        p.restore()
    p.setBrush(QColor(middle))
    p.drawEllipse(QPointF(0, 0), radius * 0.25, radius * 0.25)
    p.restore()


class PixelLogo(QWidget):
    '''Bilingual pixel logo: "SakuraJack" with "桜ジャック" (Sakura Jakku) underneath.
    The text is drawn small without smoothing and scaled up, so it matches the pixel scene.'''

    def __init__(self, parent=None):
        ''':param parent: parent widget'''
        super().__init__(parent)
        self.setFixedSize(330, 86)
        self.setToolTip("SakuraJack 桜ジャック - a game of 21")

    def paintEvent(self, event):
        '''Draws the logo into a small image (outline, shadow, text), then scales it up 3x.
        :param event: QPaintEvent (unused)'''
        scale = 3
        small = QImage(self.width() // scale, self.height() // scale, QImage.Format.Format_ARGB32)
        small.fill(Qt.GlobalColor.transparent)
        p = QPainter(small)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, False)
        title = QFont("Arial Black")
        title.setBold(True)
        title.setPixelSize(15)
        title.setStyleStrategy(QFont.StyleStrategy.NoAntialias)
        self.outlined_text(p, title, 13, 2, "SakuraJack", "#FFE1EA", "#5A1630")
        p.end()
        screen = QPainter(self)
        screen.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        screen.drawImage(self.rect(), small)
        # Japanese is drawn at full resolution: kanji like 桜 have too much detail to survive pixelation
        jp = QFont("Hiragino Sans")
        jp.setBold(True)
        jp.setPixelSize(22)
        self.outlined_text(screen, jp, 44, 54, "桜ジャック", "#FFF4D6", "#5A1630", width=2)
        screen.setRenderHint(QPainter.RenderHint.Antialiasing)
        draw_sakura(screen, QPointF(18, 22), 15, "#F7A8C0", "#FFE08A")

    def outlined_text(self, p, font, x, y, text, fill, outline, width=1):
        '''Text with an outline and drop shadow so it reads on any background.
        :param p: QPainter   :param font: QFont   :param x, y: top-left   :param text: str
        :param fill: text colour   :param outline: outline colour   :param width: outline thickness'''
        p.setFont(font)
        box = QRectF(x, y, 300, 40)
        flags = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
        p.setPen(QColor(0, 0, 0, 120))
        p.drawText(box.translated(width, 2 * width), flags, text)
        p.setPen(QColor(outline))
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            p.drawText(box.translated(dx * width, dy * width), flags, text)
        p.setPen(QColor(fill))
        p.drawText(box, flags, text)


# Result styles: (word, kanji, colour, symbol). The word and symbol mean the result is never shown by colour alone.
RESULTS = {"win": ("YOU WIN", "勝", "#2E8B57", "✓"),
           "lose": ("YOU LOSE", "負", "#C0262D", "✗"),
           "push": ("PUSH", "分", "#5A6478", "=")}


class ResultStamp(QWidget):
    '''End-of-round feedback: a hanko-style stamp with the kanji, a big result word and the reason.
    It pops in with a small overshoot and ignores the mouse so the buttons underneath still work.'''

    def __init__(self, parent=None):
        ''':param parent: the table panel it sits on'''
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.result = "push"
        self.message = ""
        self.pop = 1.0
        self.animation = None
        self.hide()

    def show_result(self, result, message, animated=True):
        '''Shows the stamp. :param result: "win", "lose" or "push"   :param message: reason text
        :param animated: False shows it without the pop'''
        self.result, self.message = result, message
        self.raise_()
        self.show()
        self.pop = 0.0 if animated else 1.0
        if animated:
            self.animation = QVariantAnimation(self)
            self.animation.setStartValue(0.0)
            self.animation.setEndValue(1.0)
            self.animation.setDuration(450)
            self.animation.setEasingCurve(QEasingCurve.Type.OutBack)
            self.animation.valueChanged.connect(self.set_pop)
            self.animation.start()
        self.update()

    def set_pop(self, value):
        '''Animation step. :param value: 0-1 (slightly above 1 during the overshoot)'''
        self.pop = value
        self.update()

    def paintEvent(self, event):
        '''Rounded ivory panel with a coloured border, the circular stamp, the result word and the message.
        :param event: QPaintEvent (unused)'''
        word, kanji, colour, symbol = RESULTS[self.result]
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(self.width() / 2, self.height() / 2)
        # fit: on a small window the stamp is given a smaller box, so it shrinks to stay inside it
        fit = min(1.0, self.height() / 190, max(self.width() - 20, 200) / 440)
        scale = max(self.pop, 0.01) * fit
        p.scale(scale, scale)
        p.setOpacity(min(1.0, self.pop * 1.4))
        w, h = min(self.width() - 20, 520), 130
        panel = QRectF(-w / 2, -h / 2, w, h)
        p.setPen(QPen(QColor(colour), 4))
        p.setBrush(QColor(255, 251, 242, 245))
        p.drawRoundedRect(panel, 16, 16)
        stamp = QPointF(panel.left() + 72, 0)
        p.setPen(QPen(QColor(colour), 4))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(stamp, 44, 44)
        p.drawEllipse(stamp, 37, 37)
        font = QFont("Hiragino Mincho ProN")
        font.setPixelSize(42)
        font.setBold(True)
        p.setFont(font)
        p.setPen(QColor(colour))
        p.drawText(QRectF(stamp.x() - 40, -40, 80, 80), Qt.AlignmentFlag.AlignCenter, kanji)
        text_box = QRectF(stamp.x() + 64, -h / 2 + 18, w - 150, 56)
        font = QFont("Arial Black")
        font.setPixelSize(38)
        font.setBold(True)
        p.setFont(font)
        p.drawText(text_box, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"{symbol} {word}")
        font = QFont()
        font.setPixelSize(19)
        p.setFont(font)
        p.setPen(QColor("#2A2230"))
        p.drawText(text_box.translated(0, 52), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.message)