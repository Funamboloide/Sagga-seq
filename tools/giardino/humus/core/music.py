# SPDX-License-Identifier: GPL-3.0-only
"""Scales, chords and note names (Italian naming)."""
from __future__ import annotations

NOTE_NAMES_IT = ["DO", "DO#", "RE", "RE#", "MI", "FA", "FA#", "SOL", "SOL#", "LA", "LA#", "SI"]
NOTE_NAMES_EN = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# Harmony always runs on a seven-note scale: chords are stacked thirds in it.
SCALES: dict[str, list[int]] = {
    "minore": [0, 2, 3, 5, 7, 8, 10],          # aeolian
    "dorico": [0, 2, 3, 5, 7, 9, 10],
    "frigio": [0, 1, 3, 5, 7, 8, 10],
    "maggiore": [0, 2, 4, 5, 7, 9, 11],        # ionian
    "misolidio": [0, 2, 4, 5, 7, 9, 10],
    "lidio": [0, 2, 4, 6, 7, 9, 11],
    "locrio": [0, 1, 3, 5, 6, 8, 10],
    "minore armonica": [0, 2, 3, 5, 7, 8, 11],
    "minore melodica": [0, 2, 3, 5, 7, 9, 11],
    "frigio dominante": [0, 1, 4, 5, 7, 8, 10],
}
SCALE_ORDER = list(SCALES)

# Melodic colour filters applied on top of the harmony scale (lead lines).
COLOURS: dict[str, list[int] | None] = {
    "scala": None,
    "pentatonica": [0, 2, 4],    # chord tones 1-3-5 plus the 2nd (see snap)
}

ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII"]


def note_name(note: int, italian: bool = True) -> str:
    names = NOTE_NAMES_IT if italian else NOTE_NAMES_EN
    return f"{names[note % 12]}{note // 12 - 1}"


def pitch_class_name(pc: int, italian: bool = True) -> str:
    return (NOTE_NAMES_IT if italian else NOTE_NAMES_EN)[pc % 12]


def scale_note(root: int, scale: list[int], degree: int) -> int:
    """Semitone offset of a (possibly negative or >6) scale degree."""
    n = len(scale)
    octave, idx = divmod(degree, n)
    return root + scale[idx] + 12 * octave


def chord_tones(scale: list[int], degree: int, size: int = 3) -> list[int]:
    """Stacked thirds on a scale degree, as semitone offsets from the key root.

    size 2 = power chord (root+fifth), 3 = triad, 4 = 7th, 5 = 9th.
    """
    if size == 2:
        return [scale_note(0, scale, degree), scale_note(0, scale, degree + 4)]
    return [scale_note(0, scale, degree + 2 * i) for i in range(max(1, size))]


def chord_quality(scale: list[int], degree: int) -> str:
    """Name a chord quality (for the display), e.g. 'm', '', 'dim'."""
    t = chord_tones(scale, degree, 3)
    third, fifth = (t[1] - t[0]) % 12, (t[2] - t[0]) % 12
    if third == 3 and fifth == 7:
        return "m"
    if third == 4 and fifth == 7:
        return ""
    if third == 3 and fifth == 6:
        return "dim"
    if third == 4 and fifth == 8:
        return "+"
    return "?"


def chord_symbol(key_root: int, scale: list[int], degree: int, size: int = 3) -> str:
    """Readable chord name, e.g. 'LAm7' or 'FAmaj7'."""
    tones = chord_tones(scale, degree, max(3, size))
    root = (key_root + tones[0]) % 12
    q = chord_quality(scale, degree)
    ext = ""
    if size >= 4:
        seventh = (tones[3] - tones[0]) % 12
        ext = "7" if seventh == 10 else "maj7" if seventh == 11 else "7"
        if q == "dim" and seventh == 10:
            q, ext = "m7b5", ""
    if size >= 5:
        ext = ext.replace("7", "9") if ext else "9"
    if size == 2:
        return pitch_class_name(root) + "5"
    return pitch_class_name(root) + q + ext


def voice_chord(tones: list[int], center: int, spread: int = 0, inversion: int = 0) -> list[int]:
    """Place chord tones (semitones from key root, any octave) around a centre note.

    spread 0 = close voicing, 1 = open (every other tone up an octave),
    2 = wide (root dropped an octave). inversion rotates the stack.
    """
    if not tones:
        return []
    pcs = [t % 12 for t in tones]
    # close voicing upward from the first tone
    notes = []
    base = pcs[0]
    for pc in pcs:
        n = pc
        while notes and n <= notes[-1]:
            n += 12
        if not notes:
            n = base
        notes.append(n)
    for _ in range(inversion % max(1, len(notes))):
        notes = notes[1:] + [notes[0] + 12]
    if spread == 1 and len(notes) >= 3:
        notes = [n + (12 if i % 2 == 1 else 0) for i, n in enumerate(notes)]
        notes.sort()
    elif spread == 2 and len(notes) >= 2:
        notes = [notes[0] - 12] + notes[1:]
    # centre the stack around `center`
    mid = (notes[0] + notes[-1]) / 2.0
    shift = round((center - mid) / 12.0) * 12
    out = [n + shift for n in notes]
    return [max(0, min(127, n)) for n in out]


def nearest_in(note: int, allowed_pcs: list[int]) -> int:
    """Snap a MIDI note to the nearest pitch class in allowed_pcs."""
    if not allowed_pcs:
        return note
    best, dist = note, 99
    for d in range(0, 7):
        for cand in (note - d, note + d):
            if cand % 12 in allowed_pcs and d < dist:
                best, dist = cand, d
        if dist < 99:
            break
    return best


def fold_into_range(note: int, low: int, high: int) -> int:
    if high - low < 12:
        return max(low, min(high, note))
    while note < low:
        note += 12
    while note > high:
        note -= 12
    return note
