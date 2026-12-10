'''
SakuraJack - sound checker. Not part of the game; it reports how sound will work on this computer
and then plays each sound so you can listen.

Run it from inside the Code folder, with the SAME python you use to run the game:
    python sound_check.py
'''

import os
import sys

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
FILES = ["card_flip.wav", "win.wav", "lose.wav", "bamboo_fountain.mp3", "background.mp3"]

print("python      :", sys.executable)
print("platform    :", sys.platform)
print("folder      :", FOLDER)

try:
    from PyQt6.QtCore import QT_VERSION_STR, PYQT_VERSION_STR, QTimer
    from PyQt6.QtWidgets import QApplication
except ImportError as error:
    print("PyQt6       : NOT INSTALLED ->", error)
    sys.exit(1)
print("PyQt6       : Qt", QT_VERSION_STR, "/ PyQt", PYQT_VERSION_STR)

from audio import Audio, MULTIMEDIA, SystemAudio          # noqa: E402

print("QtMultimedia:", "installed" if MULTIMEDIA else "NOT installed (the fallback will be used)")
print("system play :", "available" if SystemAudio.available() else "NOT available")

app = QApplication(sys.argv)
sound = Audio(FOLDER)
print("sound played through:", sound.how())

print("\nfiles:")
missing = [name for name in FILES if not sound.path(name)]
for name in FILES:
    path = sound.path(name)
    print(("   ok       " if path else "   MISSING  ") + name +
          (f" {os.path.getsize(path)} bytes" if path else ""))

if not sound.ready:
    print("\nThis computer has no way to play sound. The game still runs, just silently.")
    sys.exit(1)
if missing:
    print("\nSome files are missing. Run  python make_sounds.py  to rebuild the .wav effects.")

print("\n--- listen now: one sound every 4 seconds ---")
steps = [("card flip", lambda: sound.play("card_flip")),
         ("win", lambda: sound.play("win")),
         ("lose", lambda: sound.play("lose")),
         ("bamboo fountain", sound.play_water),
         ("background music (quiet, on purpose)", sound.start_music)]

for i, (label, step) in enumerate(steps):
    QTimer.singleShot(1000 + i * 4000, lambda label=label, step=step: (print("  playing:", label), step()))
QTimer.singleShot(1000 + len(steps) * 4000, lambda: (sound.stop_all(), print("\ndone"), app.quit()))
app.exec()
