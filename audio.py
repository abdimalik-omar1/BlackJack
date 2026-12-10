'''
SakuraJack - sound. Everything the game plays goes through the Audio class in this file.

Files in assets/:
    background.mp3      quiet music, loops for as long as the game is open
    bamboo_fountain.mp3 running water and the knock of the shishi-odoshi, as the doors open
    card_flip.wav       a card being dealt or turned over
    win.wav / lose.wav  the end of a round

THERE ARE TWO WAYS TO PLAY A SOUND, and the class picks whichever one the computer has:

    QtAudio      PyQt6's own QtMultimedia. This is the one we want: Qt keeps the short effects
                 in memory so they start instantly, and it behaves the same on every system.
    SystemAudio  the sound player already built into the operating system, started with the
                 standard library (subprocess on macOS and Linux, winsound on Windows).

The fallback is needed because QtMultimedia is not always installed with PyQt6. From PyQt6 6.11
the conda build no longer includes it (it moved to a separate pyqt6-multimedia package), so on a
conda machine - which is what we develop on - "import PyQt6.QtMultimedia" fails. Rather than make
anyone install extra packages to hear the game, SystemAudio uses the player the computer already
has: afplay on macOS, winsound on Windows, ffplay / paplay / aplay / mpg123 on Linux.

Only PyQt6 and the standard library are used either way.

If neither way works, or a sound file is missing, the game runs exactly as before with no sound
and no error - sound is an extra and should never stop someone playing. The player can also switch
it off (the speaker button, or View > Sound), which matters to anyone in a shared room.

Sources: Qt 6 documentation - https://doc.qt.io/qt-6/qmediaplayer.html, https://doc.qt.io/qt-6/qsoundeffect.html
         Python documentation - https://docs.python.org/3/library/subprocess.html
'''

import os
import shutil
import subprocess
import sys

from PyQt6.QtCore import QTimer, QUrl

try:
    from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer, QSoundEffect
    MULTIMEDIA = True
except ImportError:                      # PyQt6 without the multimedia part (conda builds)
    MULTIMEDIA = False

MUSIC_VOLUME = 0.22                      # the music sits under everything else, so it is quiet
WATER_VOLUME = 0.55
EFFECTS = {"card_flip": 0.45, "win": 0.70, "lose": 0.70}      # file name (without .wav): volume
MUSIC_FILE = "background.mp3"
WATER_FILE = "bamboo_fountain.mp3"


class QtAudio:
    '''Plays sound through QtMultimedia. QSoundEffect holds the short .wav effects in memory so
    they start with no delay; QMediaPlayer streams the two longer .mp3 files.'''

    name = "QtMultimedia"

    def __init__(self, folder, path_of):
        ''':param folder: assets folder   :param path_of: function giving a file path, or None'''
        self.path_of = path_of
        self.music, self.music_output = self.make_player(MUSIC_FILE, MUSIC_VOLUME, loop=True)
        self.water, self.water_output = self.make_player(WATER_FILE, WATER_VOLUME)
        self.effects = {}
        for name, volume in EFFECTS.items():
            path = path_of(name + ".wav")
            if path:
                effect = QSoundEffect()
                effect.setSource(QUrl.fromLocalFile(path))
                effect.setVolume(volume)
                self.effects[name] = effect

    def make_player(self, name, volume, loop=False):
        '''Builds a QMediaPlayer for one .mp3. Qt needs the player and its output kept together,
        so both are returned and stored - if the output is dropped the sound stops.
        :param name: file name   :param volume: 0-1   :param loop: True to repeat forever
        :return: (player, output), or (None, None) if the file is missing'''
        path = self.path_of(name)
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
                player.mediaStatusChanged.connect(
                    lambda status, p=player: p.play() if status == QMediaPlayer.MediaStatus.EndOfMedia else None)
        return player, output

    def start_music(self):
        '''Starts the looping background music.'''
        if self.music:
            self.music.play()

    def pause_music(self):
        '''Pauses the music, keeping its place.'''
        if self.music:
            self.music.pause()

    def play_water(self):
        '''Plays the bamboo fountain once, from the beginning.'''
        if self.water:
            self.water.setPosition(0)
            self.water.play()

    def play(self, name):
        '''Plays one short effect. :param name: "card_flip", "win" or "lose"'''
        effect = self.effects.get(name)
        if effect:
            effect.play()

    def stop_all(self):
        '''Stops everything (used when the window closes).'''
        for player in (self.music, self.water):
            if player:
                player.stop()


class SystemAudio:
    '''Plays sound with the player already built into the operating system, so no extra package
    has to be installed. Each sound is a separate short-lived process; the music process is kept
    so it can be stopped, and restarted when it reaches the end of the track.'''

    name = "system player"

    def __init__(self, folder, path_of):
        ''':param folder: assets folder   :param path_of: function giving a file path, or None'''
        self.path_of = path_of
        self.music_process = None
        self.loop_timer = QTimer()
        self.loop_timer.setInterval(2000)                 # check now and then whether it has ended
        self.loop_timer.timeout.connect(self.keep_music_going)

    @staticmethod
    def player_for(path, volume):
        '''Works out the command that plays one file on this computer.
        :param path: sound file   :param volume: 0-1   :return: list of command words, or None'''
        if sys.platform == "darwin":                      # macOS always has afplay
            return ["afplay", "-v", f"{volume:.2f}", path]
        if sys.platform.startswith("win"):
            return None                                   # Windows uses winsound instead (below)
        if shutil.which("ffplay"):                        # Linux: whichever player is installed
            return ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet",
                    "-volume", str(int(volume * 100)), path]
        if path.endswith(".mp3"):
            return ["mpg123", "-q", path] if shutil.which("mpg123") else None
        for command in ("paplay", "aplay"):
            if shutil.which(command):
                return [command, path]
        return None

    @staticmethod
    def available():
        '''True when this computer has some way of playing a sound file. :return: bool'''
        if sys.platform == "darwin":
            return shutil.which("afplay") is not None
        if sys.platform.startswith("win"):
            try:
                import winsound                           # noqa: F401 - checking it imports
                return True
            except ImportError:
                return False
        return any(shutil.which(c) for c in ("ffplay", "paplay", "aplay", "mpg123"))

    def start(self, name, volume):
        '''Starts one sound and returns its process, or None.
        :param name: file name   :param volume: 0-1   :return: subprocess.Popen or None'''
        path = self.path_of(name)
        if not path:
            return None
        if sys.platform.startswith("win"):
            return self.start_windows(path)
        command = self.player_for(path, volume)
        if not command:
            return None
        try:
            # start it in the background; its own output is thrown away so it cannot block the game
            return subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:                                   # the player is not there after all
            return None

    @staticmethod
    def start_windows(path):
        '''Windows: winsound plays .wav without any outside program. :param path: sound file
        :return: None (winsound has no process to keep)'''
        if not path.endswith(".wav"):
            return None                                   # winsound cannot play .mp3
        try:
            import winsound
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
        except (ImportError, RuntimeError):
            pass
        return None

    def start_music(self):
        '''Starts the music and the timer that starts it again when the track ends.'''
        if self.music_process is None:
            self.music_process = self.start(MUSIC_FILE, MUSIC_VOLUME)
        self.loop_timer.start()

    def keep_music_going(self):
        '''Called by the timer: if the track has finished, play it again (this is the loop).'''
        if self.music_process is not None and self.music_process.poll() is not None:
            self.music_process = self.start(MUSIC_FILE, MUSIC_VOLUME)

    def pause_music(self):
        '''There is no pause, so the music is stopped; turning sound back on starts it again.'''
        self.loop_timer.stop()
        if self.music_process is not None:
            self.music_process.terminate()
            self.music_process = None

    def play_water(self):
        '''Plays the bamboo fountain once.'''
        self.start(WATER_FILE, WATER_VOLUME)

    def play(self, name):
        '''Plays one short effect. :param name: "card_flip", "win" or "lose"'''
        if name in EFFECTS:
            self.start(name + ".wav", EFFECTS[name])

    def stop_all(self):
        '''Stops the music (used when the window closes, so nothing is left playing).'''
        self.pause_music()


class Audio:
    '''All of the game's sound in one place. The rest of the game only ever talks to this class,
    so it never has to know which of the two ways above is being used.
        enabled     False mutes everything (the player's choice)
        ready       False when this computer cannot play sound at all - every method then does nothing
        backend     the QtAudio or SystemAudio doing the work, or None'''

    def __init__(self, folder):
        ''':param folder: path of the assets folder'''
        self.folder = folder
        self.enabled = True
        if MULTIMEDIA:
            self.backend = QtAudio(folder, self.path)
        elif SystemAudio.available():
            self.backend = SystemAudio(folder, self.path)
        else:
            self.backend = None
        self.ready = self.backend is not None

    def path(self, name):
        '''Full path of a sound file, or None if it is not there.
        :param name: file name   :return: path or None'''
        full = os.path.join(self.folder, name)
        return full if os.path.exists(full) else None

    def how(self):
        '''Which way sound is being played, for the Help box. :return: text'''
        return self.backend.name if self.backend else "not available"

    def start_music(self):
        '''Starts the background music, if sound is on.'''
        if self.ready and self.enabled:
            self.backend.start_music()

    def play_water(self):
        '''Plays the bamboo fountain once (used as the house doors open).'''
        if self.ready and self.enabled:
            self.backend.play_water()

    def play(self, name):
        '''Plays one short effect. :param name: "card_flip", "win" or "lose"'''
        if self.ready and self.enabled:
            self.backend.play(name)

    def set_enabled(self, enabled):
        '''Turns all sound on or off. :param enabled: True for sound on'''
        self.enabled = enabled
        if not self.ready:
            return
        if enabled:
            self.backend.start_music()
        else:
            self.backend.pause_music()

    def stop_all(self):
        '''Stops everything, so nothing carries on playing after the window is closed.'''
        if self.ready:
            self.backend.stop_all()
