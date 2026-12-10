'''
SakuraJack - sound, using QtMultimedia (part of PyQt6, so no outside library is needed).

Two kinds of sound are used, because Qt handles them differently:
    QMediaPlayer   plays compressed files (.mp3). Used for the looping background music and for
                   the bamboo fountain, which are both long.
    QSoundEffect   keeps a short uncompressed file (.wav) in memory and starts it instantly, with
                   no delay. Used for the three game effects, which have to land on the action.

Files in assets/:
    background.mp3      quiet music, loops for as long as the game is open
    bamboo_fountain.mp3 running water with the knock of the shishi-odoshi, played as the doors open
    card_flip.wav       a card being dealt or turned over
    win.wav / lose.wav  the end of a round

Everything here fails quietly. If QtMultimedia is not installed, or a sound file is missing, the
game runs exactly as before with no sound and no error, because sound is an extra and should never
stop someone playing. Sound can also be switched off by the player (the speaker button, or View >
Sound), which matters for anyone in a shared room and for anyone who finds sound distracting.

Source: Qt 6 documentation - https://doc.qt.io/qt-6/qmediaplayer.html, https://doc.qt.io/qt-6/qsoundeffect.html
'''

import os

from PyQt6.QtCore import QUrl

try:
    from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer, QSoundEffect
    MULTIMEDIA = True
except ImportError:                      # PyQt6 installed without the multimedia part
    MULTIMEDIA = False

MUSIC_VOLUME = 0.22                      # the music sits under everything else, so it is quiet
WATER_VOLUME = 0.55
EFFECTS = {"card_flip": 0.45, "win": 0.70, "lose": 0.70}      # file name (without .wav): volume


class Audio:
    '''All of the game's sound in one place.
        enabled     False mutes everything (the player's choice)
        ready       False when QtMultimedia is missing - every method then does nothing'''

    def __init__(self, folder):
        ''':param folder: path of the assets folder'''
        self.folder = folder
        self.enabled = True
        self.ready = MULTIMEDIA
        self.music = None
        self.water = None
        self.effects = {}
        if not self.ready:
            return
        self.music, self.music_output = self.make_player("background.mp3", MUSIC_VOLUME, loop=True)
        self.water, self.water_output = self.make_player("bamboo_fountain.mp3", WATER_VOLUME)
        for name, volume in EFFECTS.items():
            path = self.path(name + ".wav")
            if path:
                effect = QSoundEffect()
                effect.setSource(QUrl.fromLocalFile(path))
                effect.setVolume(volume)
                self.effects[name] = effect

    def path(self, name):
        '''Full path of a sound file, or None if it is not there.
        :param name: file name   :return: path or None'''
        full = os.path.join(self.folder, name)
        return full if os.path.exists(full) else None

    def make_player(self, name, volume, loop=False):
        '''Builds a QMediaPlayer for one .mp3. Qt needs the player and its output kept together,
        so both are returned and stored - if the output is dropped the sound stops.
        :param name: file name   :param volume: 0-1   :param loop: True to repeat forever
        :return: (player, output) or (None, None) if the file is missing'''
        path = self.path(name)
        if not path:
            return None, None
        output = QAudioOutput()
        output.setVolume(volume)
        player = QMediaPlayer()
        player.setAudioOutput(output)
        player.setSource(QUrl.fromLocalFile(path))
        if loop:
            try:
                player.setLoops(QMediaPlayer.Loops.Infinite)
            except (AttributeError, TypeError):       # older Qt: start it again when it ends
                player.mediaStatusChanged.connect(lambda status: self.repeat(player, status))
        return player, output

    def repeat(self, player, status):
        '''Starts the music again when it reaches the end (only used on older Qt versions).
        :param player: QMediaPlayer   :param status: QMediaPlayer.MediaStatus'''
        if status == QMediaPlayer.MediaStatus.EndOfMedia and self.enabled:
            player.setPosition(0)
            player.play()

    # ---- playing ----
    def start_music(self):
        '''Starts the background music, if sound is on.'''
        if self.music and self.enabled:
            self.music.play()

    def play_water(self):
        '''Plays the bamboo fountain once, from the beginning (used as the house doors open).'''
        if self.water and self.enabled:
            self.water.setPosition(0)
            self.water.play()

    def play(self, name):
        '''Plays one short effect. :param name: "card_flip", "win" or "lose"'''
        effect = self.effects.get(name)
        if effect and self.enabled:
            effect.play()

    def set_enabled(self, enabled):
        '''Turns all sound on or off. The music keeps its place so it carries on where it stopped.
        :param enabled: True for sound on'''
        self.enabled = enabled
        if not self.music:
            return
        if enabled:
            self.music.play()
        else:
            self.music.pause()
            if self.water:
                self.water.stop()
