'''
SakuraJack 桜ジャック - a game of 21 (Blackjack) in PyQt6.
HCI & GUI Programming - Group Project (A3)

Files (modular, Model - View - Controller):
    game_logic.py   Game21: deck, hands, scoring, dealer policy, result, scoreboard (the model)
    app.py          MainWindow: builds the window and reacts to the buttons (view + controller)
    scene.py        SakuraScene: animated pixel-art background (custom widget)
    widgets.py      CardWidget, PixelLogo, ResultStamp (custom painted widgets)
    intro.py        IntroScreen: welcome, rules and the opening shoji doors
    audio.py        Audio: background music and the game sound effects (QtMultimedia)
    make_sounds.py  the small script that generated our three .wav effects
    assets/         style_day.qss, style_night.qss (external stylesheets), icons/ and the sound files

ADDITIONAL FEATURES (for the 20 marks):
    1. Statistics tracker - wins / losses / pushes and win rate, kept across rounds, with a reset (with confirmation).
    2. Day / Night theme switcher - swaps the stylesheet and the scene (moon, stars, lanterns, fireflies).
    3. Sound - looping background music, the bamboo fountain as the doors open, and effects for
       dealing a card, winning and losing; all of it can be switched off (speaker button or V).
    Accessibility extras: Reduce Motion option, sound off, keyboard shortcuts for everything,
    large fonts, tooltips, and a layout that keeps the cards readable in a small window.

Sources: Qt 6 documentation - https://doc.qt.io/qt-6/qwidget.html, https://doc.qt.io/qt-6/qpainter.html,
         https://doc.qt.io/qt-6/stylesheet-reference.html, https://doc.qt.io/qt-6/qvariantanimation.html
'''

import os
import sys

from PyQt6.QtCore import QEvent, QSize, Qt, QTimer
from PyQt6.QtGui import QAction, QIcon, QKeySequence
from PyQt6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel, QLayout, QMainWindow,
                             QMessageBox, QPushButton, QSizePolicy, QVBoxLayout, QWidget)

# this project uses a modular approach - UI logic (this file) and game logic are kept separate
from audio import Audio
from game_logic import Game21
from scene import SakuraScene
from intro import IntroScreen
from widgets import CardWidget, PixelLogo, ResultStamp

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
DEAL_DELAY = 260          # ms between cards at the start of a round
DEALER_DELAY = 700        # ms between the dealer's extra cards, so the player can follow them


def asset(*parts):
    '''Full path of a file in the assets folder. :param parts: folder / file names'''
    return os.path.join(ASSETS, *parts)


class MainWindow(QMainWindow):
    '''The game window.
        game        Game21 model (deck, hands, scoreboard)
        night       True when the night theme is on
        reduce_motion   True when animations are switched off (accessibility)
        audio       Audio: the music and sound effects (accessibility: can be switched off)
        round_id    increases every new round; delayed steps from an older round check it and do nothing'''

    def __init__(self):
        '''Creates the model, builds the interface and deals the first round.'''
        super().__init__()
        self.setWindowTitle("SakuraJack 桜ジャック - Game of 21")
        self.setWindowIcon(QIcon(asset("icons", "sakura.png")))
        self.resize(1360, 820)
        self.setMinimumSize(1040, 620)           # the cards shrink to fit, so a short window still works
        self.game = Game21()
        self.audio = Audio(ASSETS)
        self.night = False
        self.reduce_motion = False
        self.round_id = 0
        self.initUI()
        self.apply_theme(False)
        self.audio.start_music()
        self.show_intro()                      # the first round is dealt once the intro doors open

    # ---- building the interface ----
    def initUI(self):
        '''The animated scene fills the window; the logo, scoreboard and the game table sit on top of it.'''
        self.scene = SakuraScene()
        self.setCentralWidget(self.scene)
        root = QVBoxLayout(self.scene)
        root.setContentsMargins(18, 12, 18, 16)
        root.setSpacing(10)
        top = QHBoxLayout()
        top.addWidget(PixelLogo())
        top.addStretch(1)
        top.addWidget(self.make_stats_panel())
        root.addLayout(top)
        middle = QHBoxLayout()
        middle.addStretch(1)
        self.table = self.make_table()
        middle.addWidget(self.table, 6)
        middle.addStretch(1)
        root.addLayout(middle, 1)
        self.intro = IntroScreen(self.scene, self.on_new_round, self.audio.play_water)
        self.scene.installEventFilter(self)      # keep the intro the same size as the window
        self.create_menus()
        self.set_play_enabled(False)
        self.update_sound_button()
        if not self.audio.ready:                 # no way to play sound on this computer: say so, carry on
            for item in (self.sound_button, self.soundAction):
                item.setEnabled(False)
                item.setToolTip("This computer has no sound player available")

    def make_stats_panel(self):
        '''Scoreboard chip (additional feature 1) plus the day / night and sound buttons
        (additional features 2 and 3). :return: QFrame'''
        chip = QFrame()
        chip.setObjectName("chip")
        layout = QHBoxLayout(chip)
        layout.setContentsMargins(14, 6, 8, 6)
        layout.setSpacing(2)                     # the labels already have their own padding
        self.stat_labels = {}
        for key, text in (("win", "勝 Wins"), ("lose", "負 Losses"), ("push", "分 Pushes")):
            label = QLabel()
            label.setObjectName("stat")
            label.setToolTip(f"{text[2:]} this session")
            self.stat_labels[key] = (label, text)
            layout.addWidget(label)
        self.rate_label = QLabel()
        self.rate_label.setObjectName("stat")
        layout.addWidget(self.rate_label)
        self.theme_button = QPushButton()
        self.theme_button.setObjectName("iconButton")
        self.theme_button.setToolTip("Switch day / night theme (T)")
        self.theme_button.clicked.connect(lambda: self.apply_theme(not self.night))
        layout.addWidget(self.theme_button)
        self.sound_button = QPushButton()
        self.sound_button.setObjectName("soundButton")      # icon only, to keep the chip narrow
        self.sound_button.setIconSize(QSize(20, 20))
        self.sound_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.sound_button.clicked.connect(self.toggle_sound)
        layout.addWidget(self.sound_button)
        return chip

    def make_hand_section(self, title):
        '''One hand: a title, a total badge and a row for the cards.
        :param title: heading text   :return: (frame, cards layout, total label, cards area)'''
        frame = QFrame()
        frame.setObjectName("hand")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 10, 16, 12)
        layout.setSpacing(6)
        header = QHBoxLayout()
        heading = QLabel(title)
        heading.setObjectName("handTitle")
        total = QLabel("-")
        total.setObjectName("total")
        total.setAlignment(Qt.AlignmentFlag.AlignCenter)
        total.setToolTip("Hand total")
        header.addWidget(heading)
        header.addStretch(1)
        header.addWidget(total)
        area = QWidget()
        # The cards have a fixed size, so normally the layout would refuse to make this panel any
        # shorter than they are and they would spill out over the panel below. Ignored means the
        # panel is free to shrink; resize_cards then fits the cards into the height it really got.
        area.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
        area.setMinimumHeight(54)
        cards = QHBoxLayout(area)
        cards.setContentsMargins(0, 2, 0, 2)
        cards.setSpacing(12)
        cards.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cards.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        layout.addLayout(header)
        layout.addWidget(area, 1)
        return frame, cards, total, area

    def make_button(self, text, name, key, tip, slot):
        '''Big game button with an icon; its shortcut letter is shown on it.
        :param text: label   :param name: style name and icon file   :param key: shortcut letter
        :param tip: tooltip   :param slot: method to run   :return: QPushButton'''
        button = QPushButton(f"{text}  ({key})")
        button.setObjectName(name)
        button.setIcon(QIcon(asset("icons", name + ".png")))
        button.setIconSize(QSize(24, 24))
        button.setToolTip(tip)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(slot)
        return button

    def make_table(self):
        '''The lacquered game table: dealer hand, turn message, player hand, buttons, rules hint.
        :return: QFrame'''
        table = QFrame()
        table.setObjectName("table")
        table.setMaximumWidth(820)
        table.setMinimumWidth(640)
        layout = QVBoxLayout(table)
        layout.setContentsMargins(26, 18, 26, 16)
        layout.setSpacing(10)
        self.dealerFrame, self.dealerCardsLayout, self.dealerTotal, self.dealerCardsArea = \
            self.make_hand_section("Dealer  親")
        self.playerFrame, self.playerCardsLayout, self.playerTotal, self.playerCardsArea = \
            self.make_hand_section("You  あなた")
        self.turnLabel = QLabel()
        self.turnLabel.setObjectName("turn")
        self.turnLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hitButton = self.make_button("Hit", "hit", "H", "Take another card", self.on_hit)
        self.standButton = self.make_button("Stand", "stand", "S", "Keep your hand - the dealer plays", self.on_stand)
        self.newButton = self.make_button("New Round", "new", "N", "Shuffle and deal a new round", self.on_new_round)
        buttons = QHBoxLayout()
        buttons.setSpacing(16)
        buttons.addStretch(1)
        for button in (self.hitButton, self.standButton, self.newButton):
            buttons.addWidget(button)
        buttons.addStretch(1)
        hint = QLabel("Closest to 21 wins  ·  Ace = 1 or 11  ·  Dealer stands on 17")
        hint.setObjectName("hint")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.dealerFrame, 1)
        layout.addWidget(self.turnLabel)
        layout.addWidget(self.playerFrame, 1)
        layout.addLayout(buttons)
        layout.addWidget(hint)
        self.stamp = ResultStamp(table)
        table.installEventFilter(self)            # move the stamp whenever the table changes size
        for area in (self.dealerCardsArea, self.playerCardsArea):
            area.installEventFilter(self)         # re-fit the cards whenever their panel changes size
        return table

    def create_menus(self):
        '''Game, View and Help menus. Every action has a shortcut; the menu bar stays inside the window.'''
        bar = self.menuBar()
        bar.setNativeMenuBar(False)
        game = bar.addMenu("&Game")
        self.newAction = self.add_action(game, "New Round", "N", self.on_new_round)
        self.hitAction = self.add_action(game, "Hit", "H", self.on_hit)
        self.standAction = self.add_action(game, "Stand", "S", self.on_stand)
        game.addSeparator()
        self.add_action(game, "Reset Statistics...", "Ctrl+R", self.reset_stats)
        game.addSeparator()
        self.add_action(game, "Quit", "Ctrl+Q", self.close)
        view = bar.addMenu("&View")
        self.nightAction = self.add_action(view, "Night Mode", "T", lambda: self.apply_theme(not self.night))
        self.nightAction.setCheckable(True)
        self.motionAction = self.add_action(view, "Reduce Motion", "M", self.toggle_motion)
        self.motionAction.setCheckable(True)
        self.soundAction = self.add_action(view, "Sound", "V", self.toggle_sound)
        self.soundAction.setCheckable(True)
        self.soundAction.setChecked(True)
        help_menu = bar.addMenu("&Help")
        self.add_action(help_menu, "How to Play", "F1", self.show_help)
        self.add_action(help_menu, "Show Intro", "Ctrl+I", self.show_intro)

    def add_action(self, menu, text, shortcut, slot):
        '''Adds one menu item with a keyboard shortcut. :param menu: QMenu   :param text: label
        :param shortcut: key sequence text   :param slot: method to run   :return: QAction'''
        action = QAction(text, self)
        action.setShortcut(QKeySequence(shortcut))
        action.triggered.connect(slot)
        menu.addAction(action)
        return action

    # ---- button actions ----
    def on_hit(self):
        '''Player takes a card. Over 21 ends the round; exactly 21 stands automatically.'''
        if not self.hitButton.isEnabled():
            return
        card = self.game.player_hit()
        self.add_card(self.playerCardsLayout, card)
        self.update_totals()
        if self.game.player_bust():
            self.end_round()
        elif self.game.player_total() == 21:
            self.on_stand()

    def on_stand(self):
        '''Player ends the turn: the dealer's hidden card flips, then the dealer draws to 17, one card at a time.'''
        if self.game.round_over or self.game.dealer_hidden_revealed:
            return
        self.set_play_enabled(False)
        self.set_turn("Dealer's turn  ·  親の番", "dealer")
        self.game.reveal_dealer_card()
        self.update_dealer_cards(full=True)
        self.update_totals()
        drawn = self.game.play_dealer_turn()
        delay = 0 if self.reduce_motion else DEALER_DELAY
        for i, card in enumerate(drawn):
            self.after((i + 1) * delay, lambda card=card: self.deal_dealer_extra(card))
        self.after((len(drawn) + 1) * delay, self.end_round)

    def on_new_round(self):
        '''Shuffles a new deck and deals. Any steps still waiting from the old round are cancelled.'''
        if not self.intro.isHidden():            # the doors are still shut
            return
        self.round_id += 1
        self.game.new_round()
        self.game.deal_initial_cards()
        self.new_round_setup()

    # ---- helper methods ----
    def after(self, ms, step):
        '''Runs a step later, but only if it still belongs to the current round.
        :param ms: delay in milliseconds   :param step: function to run'''
        round_id = self.round_id
        QTimer.singleShot(ms, lambda: step() if round_id == self.round_id else None)

    def clear_layout(self, layout):
        '''Removes every card from a layout. :param layout: QHBoxLayout'''
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.hide()                  # hide at once; Qt deletes it at the next quiet moment
                widget.setParent(None)
                widget.deleteLater()

    def add_card(self, layout, card_text, face_up=True):
        '''Adds a card widget to a hand and plays the deal animation.
        :param layout: dealer or player cards layout   :param card_text: e.g. "K♦"   :param face_up: False for the hidden card'''
        card = CardWidget(card_text, face_up)
        layout.addWidget(card)
        self.resize_cards()
        card.deal(animated=not self.reduce_motion)
        self.audio.play("card_flip")

    def update_dealer_cards(self, full=False):
        '''Shows the dealer's cards; the first stays face down until full is True, then it flips over.
        :param full: True once the hidden card should be revealed'''
        if self.dealerCardsLayout.count() == 0:
            for i, card in enumerate(self.game.dealer_hand):
                self.add_card(self.dealerCardsLayout, card, face_up=(i != 0 or full))
        elif full:
            first = self.dealerCardsLayout.itemAt(0).widget()
            first.reveal(animated=not self.reduce_motion)
            self.audio.play("card_flip")                     # the hidden card turning over

    def deal_dealer_extra(self, card):
        '''Shows one card the dealer drew. :param card: card string'''
        self.add_card(self.dealerCardsLayout, card)
        self.update_totals()

    def deal_one(self, who, index):
        '''Deals one of the four opening cards onto the table.
        :param who: "player" or "dealer"   :param index: 0 or 1 (the dealer's card 0 is face down)'''
        if who == "player":
            self.add_card(self.playerCardsLayout, self.game.player_hand[index])
        else:
            self.add_card(self.dealerCardsLayout, self.game.dealer_hand[index], face_up=(index != 0))
        self.update_totals()

    def new_round_setup(self):
        '''Clears the table, slides the house doors shut and open again, then deals four cards in turn.'''
        self.stamp.hide()
        self.clear_layout(self.dealerCardsLayout)
        self.clear_layout(self.playerCardsLayout)
        self.dealerTotal.setText("-")
        self.playerTotal.setText("-")
        self.set_play_enabled(False)
        self.set_turn("Dealing...  配っています", None)
        self.scene.set_doors(False)
        delay = 0 if self.reduce_motion else DEAL_DELAY
        self.after(delay + 120, lambda: self.scene.set_doors(True))
        for i, (who, index) in enumerate((("player", 0), ("dealer", 0), ("player", 1), ("dealer", 1))):
            self.after(delay * (i + 1), lambda who=who, index=index: self.deal_one(who, index))
        self.after(delay * 5, self.start_player_turn)

    def start_player_turn(self):
        '''After the deal: the player plays, unless they already have 21 (then the dealer plays at once).'''
        if self.game.player_total() == 21:
            self.set_turn("21!  Dealer's turn  ·  親の番", "dealer")
            self.on_stand()
            return
        self.set_play_enabled(True)
        self.set_turn("Your turn - Hit or Stand  ·  あなたの番", "player")
        self.hitButton.setFocus()

    def end_round(self):
        '''Disables Hit / Stand, reveals the dealer card, records and shows the result.'''
        self.set_play_enabled(False)
        if not self.game.dealer_hidden_revealed:
            self.game.reveal_dealer_card()
            self.update_dealer_cards(full=True)
        result, message = self.game.finish_round()
        self.update_totals()
        self.update_stats()
        self.set_turn("Round over - press New Round (N)", None)
        self.after(0 if self.reduce_motion else 450, lambda: self.show_stamp(result, message))
        self.newButton.setFocus()

    def show_stamp(self, result, message):
        '''Shows the win / lose / push stamp; a win also makes petals burst in the scene.
        :param result: "win", "lose" or "push"   :param message: reason text'''
        self.place_stamp()
        self.stamp.show_result(result, message, animated=not self.reduce_motion)
        if result in ("win", "lose"):            # a push is a draw, so it gets no win or lose sound
            self.audio.play(result)
        if result == "win":
            self.scene.celebrate()

    # ---- keeping the display in step with the model ----
    def set_play_enabled(self, enabled):
        '''Hit and Stand (buttons and shortcuts) only work during the player's turn.
        :param enabled: True during the player's turn'''
        for item in (self.hitButton, self.standButton, self.hitAction, self.standAction):
            item.setEnabled(enabled)

    def set_turn(self, text, active):
        '''Shows whose turn it is and highlights that hand.
        :param text: message   :param active: "player", "dealer" or None'''
        self.turnLabel.setText(text)
        for frame, name in ((self.playerFrame, "player"), (self.dealerFrame, "dealer")):
            frame.setProperty("active", name == active)
            frame.style().unpolish(frame)             # re-apply the stylesheet for the new property
            frame.style().polish(frame)

    def update_totals(self):
        '''Totals on the badges: the dealer shows only the visible card while one is hidden;
        "soft" means an Ace is counted as 11; BUST is spelled out.'''
        player = self.game.player_total()
        soft = " soft" if self.game.is_soft(self.game.player_hand) and player < 21 else ""
        self.playerTotal.setText(f"{player} BUST" if player > 21 else f"{player}{soft}")
        if self.game.dealer_hidden_revealed:
            dealer = self.game.dealer_total()
            self.dealerTotal.setText(f"{dealer} BUST" if dealer > 21 else str(dealer))
        elif len(self.game.dealer_hand) > 1 and self.dealerCardsLayout.count() > 1:
            self.dealerTotal.setText(f"{self.game.dealer_visible_total()} + ?")
        else:
            self.dealerTotal.setText("?")
        if self.dealerCardsLayout.count() == 0:
            self.dealerTotal.setText("-")
        if self.playerCardsLayout.count() == 0:
            self.playerTotal.setText("-")
        elif self.playerCardsLayout.count() == 1:
            self.playerTotal.setText(str(self.game.hand_total(self.game.player_hand[:1])))

    def update_stats(self):
        '''Refreshes the scoreboard chip (additional feature 1).'''
        for key, (label, text) in self.stat_labels.items():
            label.setText(f"{text} {self.game.stats[key]}")
        self.rate_label.setText(f"Win rate {self.game.win_rate()}%")

    def resize_cards(self):
        '''Fits the cards into the space each hand panel actually has, so they can never be cut off
        by the panel edge. Cards shrink when the window gets smaller and when a hand holds many
        cards (reflow), and they are measured against the real panel, not a guess at the table size.'''
        for layout, area in ((self.dealerCardsLayout, self.dealerCardsArea),
                             (self.playerCardsLayout, self.playerCardsArea)):
            count = layout.count()
            if count == 0:
                continue
            height = area.height() if area.height() > 24 else 150      # before the first layout pass
            width = area.width() if area.width() > 80 else 560
            by_height = int((height - 6) / 1.4)                        # a card is 1.4 x as tall as it is wide
            by_width = int((width - layout.spacing() * (count - 1) - 6) / count)
            size = max(34, min(130, by_height, by_width))
            for i in range(count):
                layout.itemAt(i).widget().set_card_width(size)

    def place_stamp(self):
        '''Keeps the result stamp centred across the table, between the two hands. On a short table
        it is given a shorter box, and the stamp scales itself down to it so it covers fewer cards.'''
        height = max(110, min(190, int(self.table.height() * 0.30)))
        self.stamp.setGeometry(0, (self.table.height() - height) // 2, self.table.width(), height)

    def eventFilter(self, watched, event):
        '''Resizes the cards and stamp with the table, and the intro with the window.
        :param watched: the table, a cards panel or the scene   :param event: QEvent
        :return: False (the widget still handles the event itself)'''
        if event.type() == QEvent.Type.Resize:
            if watched is self.table:
                self.place_stamp()
            elif watched in (self.dealerCardsArea, self.playerCardsArea):
                self.resize_cards()
            elif watched is self.scene and not self.intro.isHidden():
                self.intro.setGeometry(self.scene.rect())
        return False

    # ---- additional features ----
    def apply_theme(self, night):
        '''Additional feature 2: loads the day or night external stylesheet and switches the scene.
        :param night: True for the night theme'''
        self.night = night
        with open(asset("style_night.qss" if night else "style_day.qss"), encoding="utf-8") as sheet:
            self.setStyleSheet(sheet.read())
        self.scene.set_night(night)
        self.intro.night = night
        self.intro.update()
        self.theme_button.setIcon(QIcon(asset("icons", "sun.png" if night else "moon.png")))
        self.theme_button.setText("Day" if night else "Night")
        self.nightAction.setChecked(night)
        self.update_stats()

    def show_intro(self):
        '''Shows the welcome screen with the doors shut (at start-up, or from Help > Show Intro).
        Any round still being played is simply covered; Begin deals a fresh one.'''
        self.round_id += 1                       # cancel any waiting dealer steps
        self.set_play_enabled(False)
        self.intro.start(self.night, self.reduce_motion)

    def toggle_motion(self):
        '''Accessibility: Reduce Motion stops the scene and card animations.'''
        self.reduce_motion = not self.reduce_motion
        self.motionAction.setChecked(self.reduce_motion)
        self.intro.reduce_motion = self.reduce_motion
        self.scene.set_reduce_motion(self.reduce_motion)

    def toggle_sound(self):
        '''Accessibility: turns the music and the effects on or off, from the button or View > Sound.'''
        self.audio.set_enabled(not self.audio.enabled)
        self.update_sound_button()

    def update_sound_button(self):
        '''Keeps the speaker button and the menu tick showing whether sound is on. The icon changes
        shape as well as colour, so it does not rely on colour alone to tell the two states apart.'''
        on = self.audio.enabled
        self.sound_button.setIcon(QIcon(asset("icons", "sound_on.png" if on else "sound_off.png")))
        self.sound_button.setToolTip(("Sound is on - click to mute" if on else
                                      "Sound is off - click to turn it on") + "  (V)")
        self.sound_button.setAccessibleName("Sound on" if on else "Sound off")
        self.soundAction.setChecked(on)

    def reset_stats(self):
        '''Clears the scoreboard after a confirmation, because it cannot be undone.'''
        answer = QMessageBox.question(self, "Reset Statistics", "Set wins, losses and pushes back to 0?")
        if answer == QMessageBox.StandardButton.Yes:
            self.game.reset_stats()
            self.update_stats()

    def show_help(self):
        '''Short rules of the game.'''
        QMessageBox.information(
            self, "How to Play",
            "Get closer to 21 than the dealer without going over.\n\n"
            "Number cards = their value, J / Q / K = 10, Ace = 1 or 11.\n"
            "Hit (H): take a card.   Stand (S): keep your hand.\n"
            "The dealer then draws until reaching 17 or more.\n"
            "Equal totals are a push (tie).\n\n"
            "New Round: N   ·   Night mode: T   ·   Reduce motion: M   ·   Sound: V\n"
            f"Sound is playing through: {self.audio.how()}")

    def closeEvent(self, event):
        '''Stops the music before the window closes, so nothing is left playing behind it.
        :param event: QCloseEvent'''
        self.audio.stop_all()
        super().closeEvent(event)


if __name__ == '__main__':
    app = QApplication(sys.argv)
    # macOS only fix for icons appearing
    app.setAttribute(Qt.ApplicationAttribute.AA_DontShowIconsInMenus, False)
    app.setStyle("Fusion")                       # same look on every system, fully driven by the stylesheet
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
