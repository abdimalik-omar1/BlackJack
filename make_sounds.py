'''
SakuraJack - makes the three short sound effects, so they are our own work and need no credits.

Run once from inside the Code folder:    python make_sounds.py
It writes assets/card_flip.wav, assets/win.wav and assets/lose.wav (16-bit mono, 44100 Hz),
which is the format QSoundEffect plays. Only the standard library is used (wave, math, random, struct).

The plucked notes use Karplus-Strong: fill a short buffer with noise, then play it round and round
while averaging each pair of samples. The averaging removes the high frequencies a little more on
every pass, which is what makes a plucked string (here a koto) fade the way it does.
The notes come from a pentatonic scale, the five-note scale Japanese folk music is built on.
'''

import math
import os
import random
import struct
import wave

RATE = 44100                       # samples per second (CD quality)
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")


def save(name, samples, peak=0.62):
    '''Scales the samples to a safe volume and writes them as a 16-bit mono WAV file.
    :param name: file name inside assets   :param samples: list of floats   :param peak: loudest value, 0-1'''
    loudest = max((abs(value) for value in samples), default=1.0) or 1.0
    scale = peak * 32767 / loudest
    data = b"".join(struct.pack("<h", int(max(-32767, min(32767, value * scale)))) for value in samples)
    path = os.path.join(ASSETS, name)
    with wave.open(path, "wb") as out:
        out.setnchannels(1)                     # mono
        out.setsampwidth(2)                     # 2 bytes = 16 bit
        out.setframerate(RATE)
        out.writeframes(data)
    print("wrote", path, len(samples), "samples")


def pluck(frequency, seconds, damping=0.995):
    '''One plucked note (Karplus-Strong).
    :param frequency: pitch in Hz   :param seconds: length   :param damping: 0-1, lower fades faster
    :return: list of floats'''
    size = max(2, int(RATE / frequency))
    buffer = [random.uniform(-1.0, 1.0) for _ in range(size)]
    out = []
    for i in range(int(RATE * seconds)):
        value = buffer[i % size]
        buffer[i % size] = damping * 0.5 * (value + buffer[(i + 1) % size])
        out.append(value)
    return out


def mix(tracks, seconds):
    '''Lays several notes on top of each other, each starting at its own time.
    :param tracks: list of (start in seconds, samples, volume)   :param seconds: total length
    :return: list of floats'''
    out = [0.0] * int(RATE * seconds)
    for start, samples, volume in tracks:
        offset = int(RATE * start)
        for i, value in enumerate(samples):
            if offset + i < len(out):
                out[offset + i] += value * volume
    return out


def fade_out(samples, seconds=0.06):
    '''Fades the last moment to silence so the file does not end with a click.
    :param samples: list of floats   :param seconds: fade length   :return: the same list'''
    length = min(len(samples), int(RATE * seconds))
    for i in range(length):
        samples[len(samples) - length + i] *= 1 - i / length
    return samples


def card_flip():
    '''A card being turned over: a short burst of noise that fades fast, with a soft tap under it.
    :return: list of floats'''
    out = []
    length = int(RATE * 0.13)
    previous = 0.0
    for i in range(length):
        progress = i / length
        noise = random.uniform(-1.0, 1.0)
        bright = noise - previous                      # subtracting the last sample keeps the high end only
        previous = noise
        envelope = math.exp(-14 * progress) * (1 - math.exp(-120 * progress))
        tap = math.sin(2 * math.pi * 190 * i / RATE) * math.exp(-40 * progress) * 0.5
        out.append(bright * envelope + tap)
    return fade_out(out, 0.02)


def win_chime():
    '''Winning: four plucked notes rising up a pentatonic scale, the last two together.
    :return: list of floats'''
    notes = [(0.00, 523.25, 1.00),                     # C5
             (0.13, 587.33, 0.95),                     # D5
             (0.26, 783.99, 0.90),                     # G5
             (0.39, 1046.50, 0.85),                    # C6
             (0.39, 659.25, 0.55)]                     # E6 under it, for a fuller chord
    tracks = [(start, pluck(frequency, 1.1, 0.9965), volume) for start, frequency, volume in notes]
    return fade_out(mix(tracks, 1.35), 0.2)


def lose_chime():
    '''Losing: two low plucked notes falling, damped so they sound dull rather than harsh.
    :return: list of floats'''
    notes = [(0.00, 311.13, 1.0),                      # E flat 4
             (0.20, 233.08, 0.9)]                      # B flat 3
    tracks = [(start, pluck(frequency, 0.9, 0.991), volume) for start, frequency, volume in notes]
    return fade_out(mix(tracks, 1.0), 0.2)


if __name__ == "__main__":
    random.seed(21)                                    # same files every time the script is run
    os.makedirs(ASSETS, exist_ok=True)
    save("card_flip.wav", card_flip(), peak=0.45)
    save("win.wav", win_chime())
    save("lose.wav", lose_chime())
