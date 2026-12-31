"""Generate 《微光 / A Little Light》, the original loopable score for 《途中》.

The piece is 32 bars at 80 BPM in D major: 96 seconds, stereo 44.1 kHz.
Every note, pad and reverb tail is mixed modulo the loop length, so the final
sample flows into the first with no fade or silence.  Output:

    assets/audio/a-little-light.mp3

MP3 is used because its Xing header reports the correct 96-second duration to
every browser, including when only metadata has been preloaded.  Requirements:
numpy, soundfile (libsndfile >= 1.2).
Usage: python tools/generate_music.py
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "assets" / "audio"
SR = 44100
BPM = 80.0
BEAT = 60.0 / BPM
BAR = 4.0 * BEAT
CYCLE = 8.0 * BAR
CYCLES = 4
DURATION = CYCLES * CYCLE
N = int(round(DURATION * SR))
SEED = 20261231
RNG = np.random.default_rng(SEED)

# Chord voicings: bass MIDI, pad voicing, and a mid-register arpeggio pattern.
DMAJ9 = dict(bass=38, pad=[50, 57, 61, 64, 66], arp=[62, 69, 66, 73, 76, 73, 69, 66])
BM9 = dict(bass=35, pad=[47, 54, 57, 61, 62], arp=[59, 66, 62, 69, 73, 69, 66, 62])
GMAJ9 = dict(bass=43, pad=[50, 54, 57, 59, 62], arp=[55, 62, 59, 66, 69, 66, 62, 59])
A6SUS2 = dict(bass=33, pad=[45, 52, 59, 61, 66], arp=[57, 64, 59, 61, 66, 61, 64, 59])
FSHARP_M7 = dict(bass=42, pad=[54, 61, 64, 69, 73], arp=[54, 61, 57, 64, 69, 64, 61, 57])

CYCLE_CHORDS = [
    [DMAJ9, BM9, GMAJ9, A6SUS2],
    [DMAJ9, FSHARP_M7, GMAJ9, A6SUS2],
    [DMAJ9, BM9, GMAJ9, A6SUS2],
    [DMAJ9, FSHARP_M7, GMAJ9, A6SUS2],
]

# (beat in the 8-bar cycle, MIDI note, length in beats, velocity)
THEME_A = [
    (0.5, 78, 1.5, 0.46), (2.0, 81, 1.0, 0.42), (3.0, 76, 1.0, 0.40),
    (4.0, 78, 1.5, 0.43), (6.0, 74, 2.0, 0.38),
    (8.5, 74, 1.5, 0.43), (10.0, 78, 1.0, 0.41), (11.0, 81, 1.0, 0.44),
    (12.0, 78, 1.5, 0.40), (14.0, 76, 2.0, 0.36),
    (16.5, 71, 1.5, 0.40), (18.0, 74, 1.0, 0.39), (19.0, 76, 1.0, 0.41),
    (20.0, 79, 1.5, 0.43), (22.0, 78, 1.0, 0.38), (23.0, 74, 1.0, 0.36),
    (24.5, 76, 1.5, 0.41), (26.0, 73, 1.0, 0.37), (27.0, 71, 1.0, 0.36),
    (28.0, 69, 1.5, 0.36), (30.0, 71, 1.0, 0.34), (31.0, 74, 1.0, 0.37),
]
THEME_B = [
    (0.5, 81, 2.0, 0.42), (3.0, 78, 1.0, 0.37),
    (4.5, 76, 1.0, 0.38), (6.0, 74, 2.2, 0.39),
    (8.5, 78, 1.5, 0.43), (10.5, 81, 1.0, 0.40), (11.5, 83, 0.8, 0.36),
    (12.5, 81, 1.5, 0.42), (15.0, 78, 1.5, 0.38),
    (16.5, 74, 1.5, 0.39), (18.5, 71, 1.0, 0.35), (19.5, 74, 1.0, 0.38),
    (20.5, 79, 2.0, 0.42), (23.0, 76, 1.0, 0.36),
    (24.5, 73, 1.5, 0.39), (26.5, 76, 1.0, 0.36), (27.5, 74, 1.0, 0.37),
    (28.5, 69, 2.0, 0.38), (31.0, 71, 1.0, 0.35),
]
HIGH_SPARKLE = [
    (0.5, 90, 1.0, 0.17), (10.0, 88, 1.0, 0.14), (20.0, 86, 1.0, 0.14),
    (26.0, 85, 1.0, 0.13), (30.0, 86, 1.0, 0.12),
]

# (cycle, beat in cycle, MIDI note, velocity)
BELLS = [
    (0, 1.5, 86, 0.055), (0, 16.0, 81, 0.045), (1, 9.5, 85, 0.050),
    (1, 25.5, 88, 0.045), (2, 4.0, 90, 0.055), (2, 18.0, 81, 0.042),
    (3, 11.0, 86, 0.048), (3, 29.5, 85, 0.044),
]


def hz(midi: int) -> float:
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def pan_gains(pan: float) -> tuple[float, float]:
    angle = (np.clip(pan, -1.0, 1.0) + 1.0) * math.pi / 4.0
    return float(math.cos(angle)), float(math.sin(angle))


def mix_event(buffer: np.ndarray, start: float, event: np.ndarray) -> None:
    """Add a stereo event into a circular buffer."""
    event = np.asarray(event, dtype=np.float32)
    length = min(event.shape[1], N)
    start_index = int(round(start * SR)) % N
    first = min(length, N - start_index)
    buffer[:, start_index:start_index + first] += event[:, :first]
    if first < length:
        buffer[:, :length - first] += event[:, first:length]


def envelope(t: np.ndarray, duration: float, attack: float, release: float, curve: float = 1.0) -> np.ndarray:
    """Raised-cosine attack and release with a flat sustain between them."""
    if attack <= 0:
        up = np.ones_like(t)
    else:
        x = np.clip(t / attack, 0.0, 1.0)
        up = 0.5 - 0.5 * np.cos(np.pi * x)
    release_start = duration - release
    if release <= 0:
        down = np.ones_like(t)
    else:
        x = np.clip((t - release_start) / release, 0.0, 1.0)
        down = 0.5 + 0.5 * np.cos(np.pi * x)
    return (up * down) ** curve


def pad_event(midi: int, duration: float, amp: float, pan: float, phase: float) -> np.ndarray:
    t = np.arange(int(duration * SR), dtype=np.float64) / SR
    f0 = hz(midi)
    signal = np.zeros_like(t)
    partials = ((1, 1.0), (2, 0.27), (3, 0.12), (4, 0.055), (5, 0.025))
    for harmonic, level in partials:
        f = f0 * harmonic
        # Two slightly detuned voices give the pad a slow, choral shimmer.
        signal += level * np.sin(2 * np.pi * f * 0.9985 * t + phase * harmonic)
        signal += level * 0.8 * np.sin(2 * np.pi * f * 1.0015 * t + phase * (harmonic + 0.4))
    env = envelope(t, duration, 2.1, 3.2, curve=1.0)
    tremolo = 1.0 + 0.045 * np.sin(2 * np.pi * 0.11 * t + phase)
    signal *= env * tremolo * amp
    left, right = pan_gains(pan)
    return np.vstack((signal * left, signal * right)).astype(np.float32)


def bass_event(midi: int, duration: float, amp: float) -> np.ndarray:
    t = np.arange(int(duration * SR), dtype=np.float64) / SR
    f = hz(midi)
    signal = (
        np.sin(2 * np.pi * f * t)
        + 0.32 * np.sin(2 * np.pi * 2.0 * f * t + 0.3)
        + 0.12 * np.sin(2 * np.pi * 3.0 * f * t + 0.7)
        + 0.35 * np.sin(2 * np.pi * f * 1.0012 * t + 0.2)
    )
    env = envelope(t, duration, 0.9, 2.2)
    signal *= env * amp
    left, right = pan_gains(0.0)
    return np.vstack((signal * left, signal * right)).astype(np.float32)


def piano_event(midi: int, duration: float, velocity: float, pan: float, phase: float) -> np.ndarray:
    t = np.arange(int(duration * SR), dtype=np.float64) / SR
    f0 = hz(midi)
    # Felt piano: mostly fundamental and a soft harmonic ladder, darker when
    # played quietly.  Each partial has its own decay so the tone blooms then
    # settles like a real string.
    partial_levels = (1.0, 0.40, 0.22, 0.13, 0.075, 0.045, 0.026, 0.016)
    brightness = 0.35 + 0.65 * velocity
    base_tau = float(np.clip(4.2 * (2.0 ** (-(midi - 60) / 26.0)), 1.5, 7.0))
    signal = np.zeros_like(t)
    for n, level in enumerate(partial_levels, 1):
        # tiny inharmonicity, as on a real piano
        f = f0 * n * math.sqrt(1.0 + 0.00032 * n * n)
        tau = max(0.35, base_tau / (1.0 + 0.42 * (n - 1)))
        use = level * (0.45 + brightness * (1.0 - 0.06 * (n - 1)))
        signal += use * np.sin(2 * np.pi * f * t + phase + 0.17 * n) * np.exp(-t / tau)
    # A very short, soft hammer thump.
    hammer = RNG.standard_normal(len(t)) * np.exp(-t / 0.012) * 0.02
    signal += hammer
    attack = 1.0 - np.exp(-t / 0.0085)
    tail = np.clip((duration - t) / 0.5, 0.0, 1.0)
    signal *= attack * tail * (0.075 * velocity ** 1.2)
    left, right = pan_gains(pan)
    return np.vstack((signal * left, signal * right)).astype(np.float32)


def bell_event(midi: int, duration: float, velocity: float, pan: float) -> np.ndarray:
    t = np.arange(int(duration * SR), dtype=np.float64) / SR
    f0 = hz(midi)
    signal = (
        np.sin(2 * np.pi * f0 * t)
        + 0.36 * np.sin(2 * np.pi * f0 * 2.76 * t + 0.6)
        + 0.17 * np.sin(2 * np.pi * f0 * 5.40 * t + 1.1)
        + 0.08 * np.sin(2 * np.pi * f0 * 8.9 * t + 0.2)
    )
    env = envelope(t, duration, 0.006, 0.8) * np.exp(-t / 2.6)
    signal *= env * (0.06 * velocity)
    left, right = pan_gains(pan)
    return np.vstack((signal * left, signal * right)).astype(np.float32)


def chord_at(cycle: int, bar: int) -> dict:
    """Two bars per chord; bar is zero-based within the 8-bar cycle."""
    return CYCLE_CHORDS[cycle][bar // 2]


def add_pads(dry: np.ndarray) -> None:
    pan_by_index = (-0.58, 0.32, -0.22, 0.58, 0.05)
    for cycle in range(CYCLES):
        for chord_index in range(4):
            chord = CYCLE_CHORDS[cycle][chord_index]
            start = cycle * CYCLE + chord_index * 2 * BAR
            # The pad is slightly lower in the first and last cycle so the
            # middle of the piece feels like a gentle swell.
            level = 0.022 if cycle < 3 else 0.019
            for index, midi in enumerate(chord["pad"]):
                event = pad_event(
                    midi,
                    9.2,
                    level,
                    pan_by_index[index % len(pan_by_index)],
                    RNG.uniform(0, 2 * np.pi),
                )
                mix_event(dry, start, event)
            bass = bass_event(chord["bass"], 8.0, 0.070)
            mix_event(dry, start, bass)


def add_arpeggios(dry: np.ndarray) -> None:
    for cycle in range(CYCLES):
        density = (0.55, 0.95, 0.85, 0.50)[cycle]
        for chord_index in range(4):
            chord = CYCLE_CHORDS[cycle][chord_index]
            start = cycle * CYCLE + chord_index * 2 * BAR
            pattern = chord["arp"]
            # Eight quarter-note figures per six-second chord.  The first and
            # last cycles leave a few holes so the texture can breathe.
            for step, midi in enumerate(pattern):
                if cycle in (0, 3) and step in (1, 4, 6):
                    continue
                beat_in_chord = float(step)  # one quarter-note figure per beat
                if cycle in (0, 3) and step >= 4:
                    beat_in_chord += 0.25
                velocity = RNG.uniform(0.16, 0.22) * density
                event = piano_event(
                    midi,
                    5.5,
                    velocity,
                    -0.36 + 0.10 * (step % 4) + (0.06 if cycle % 2 else 0.0),
                    RNG.uniform(0, 2 * np.pi),
                )
                mix_event(dry, start + beat_in_chord * BEAT, event)


def add_melody(dry: np.ndarray) -> None:
    for cycle in range(CYCLES):
        theme = THEME_A if cycle in (0, 2) else THEME_B
        base = cycle * CYCLE
        for beat, midi, length, velocity in theme:
            level = velocity * (0.92 if cycle == 0 else 1.0)
            if cycle == 3:
                level *= 0.94
            event = piano_event(
                midi,
                8.0,
                level,
                -0.10 + 0.16 * math.sin(beat * 0.7 + cycle),
                RNG.uniform(0, 2 * np.pi),
            )
            mix_event(dry, base + beat * BEAT, event)
        if cycle == 2:
            # A faint octave shadow in the middle cycle.
            for beat, midi, length, velocity in HIGH_SPARKLE:
                event = piano_event(
                    midi,
                    7.0,
                    velocity,
                    0.25 * math.sin(beat * 1.3),
                    RNG.uniform(0, 2 * np.pi),
                )
                mix_event(dry, base + beat * BEAT, event)
    for cycle, beat, midi, velocity in BELLS:
        event = bell_event(midi, 9.0, velocity, 0.3 if cycle % 2 else -0.3)
        mix_event(dry, cycle * CYCLE + beat * BEAT, event)


def filtered_noise(length: int, color: float, cutoff: float) -> np.ndarray:
    """Circular noise bed: coloured in the frequency domain, so it loops."""
    white = RNG.standard_normal(length)
    spectrum = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(length, 1.0 / SR)
    shape = (1.0 / np.maximum(freqs, 25.0) ** (color / 2.0))
    shape *= 1.0 / np.sqrt(1.0 + (freqs / cutoff) ** 6)
    shape[freqs < 18.0] = 0.0
    out = np.fft.irfft(spectrum * shape, n=length)
    return out / max(1e-9, np.std(out))


def add_air(dry: np.ndarray) -> None:
    t = np.arange(N, dtype=np.float64) / SR
    for channel in range(2):
        noise = filtered_noise(N, 1.05, 3000.0)
        motion = 1.0 + 0.16 * np.sin(2 * np.pi * t / 24.0 + channel * 1.1)
        dry[channel] += (noise * motion * 0.0028).astype(np.float32)


def make_reverb_impulse() -> np.ndarray:
    length = int(4.8 * SR)
    t = np.arange(length, dtype=np.float64) / SR
    out = np.zeros((2, length), dtype=np.float32)
    for channel in range(2):
        noise = RNG.standard_normal(length)
        spectrum = np.fft.rfft(noise)
        freqs = np.fft.rfftfreq(length, 1.0 / SR)
        # A dark, wide hall: high frequencies die quickly, lows keep the air.
        shape = 1.0 / np.sqrt(1.0 + (freqs / 4200.0) ** 2.4)
        noise = np.fft.irfft(spectrum * shape, n=length)
        noise = noise / max(1e-9, np.std(noise))
        decay = np.exp(-t / 1.35) * (1.0 + 0.18 * np.exp(-t / 0.13))
        decay[t > 4.1] *= np.clip((4.8 - t[t > 4.1]) / 0.7, 0.0, 1.0)
        impulse = noise * decay
        pre_delay = int(0.026 * SR)
        impulse[:pre_delay] = 0.0
        # A few early reflections for a sense of a room.
        for ms, level in ((17, 0.10), (31, 0.075), (47, 0.05), (73, 0.035)):
            index = pre_delay + int(ms * SR / 1000)
            if index < length:
                impulse[index] += level * (1.0 if (ms // 17 + channel) % 2 == 0 else -1.0)
        impulse /= math.sqrt(np.sum(impulse ** 2))
        out[channel] = impulse.astype(np.float32)
    return out


def reverb(dry: np.ndarray) -> np.ndarray:
    impulse = make_reverb_impulse()
    dry_spectrum = np.fft.rfft(dry, n=N, axis=1)
    impulse_spectrum = np.fft.rfft(impulse, n=N, axis=1)
    wet = np.fft.irfft(dry_spectrum * impulse_spectrum, n=N, axis=1)
    return wet.astype(np.float32)


def master(dry: np.ndarray) -> np.ndarray:
    wet = reverb(dry)
    mix = dry + 0.36 * wet

    # Circular gentle filtering: remove rumble and keep the top end soft.
    spectrum = np.fft.rfft(mix, n=N, axis=1)
    freqs = np.fft.rfftfreq(N, 1.0 / SR)
    high_pass = (freqs ** 2) / (freqs ** 2 + 30.0 ** 2)
    low_pass = 1.0 / np.sqrt(1.0 + (freqs / 12000.0) ** 6)
    mix = np.fft.irfft(spectrum * (high_pass * low_pass)[None, :], n=N, axis=1)

    mix -= mix.mean(axis=1, keepdims=True)
    rms = float(np.sqrt(np.mean(mix ** 2)))
    target_rms = 10.0 ** (-19.2 / 20.0)
    mix *= target_rms / max(rms, 1e-9)
    peak = float(np.max(np.abs(mix)))
    if peak > 0.94:
        mix *= 0.94 / peak
    return mix.astype(np.float32)


def write_audio(mix: np.ndarray) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    mp3 = OUT_DIR / "a-little-light.mp3"
    sd = np.ascontiguousarray(mix.T)
    # libsndfile's MP3 quality runs from 0.0 (largest file) to just below 1.0
    # (smallest file).  0.35 keeps the piano harmonics and long reverb clear
    # while staying around two megabytes for the 96-second piece.
    with sf.SoundFile(
        mp3, "w", samplerate=SR, channels=2, format="MP3", subtype="MPEG_LAYER_III", compression_level=0.35
    ) as handle:
        for start in range(0, N, 8192):
            handle.write(sd[start:start + 8192])
    print(f"MP3: {mp3} ({mp3.stat().st_size / 1024 / 1024:.2f} MB)")


def main() -> int:
    dry = np.zeros((2, N), dtype=np.float32)
    add_pads(dry)
    add_arpeggios(dry)
    add_melody(dry)
    add_air(dry)
    mix = master(dry)
    write_audio(mix)

    seam_jump = float(np.max(np.abs(mix[:, 0] - mix[:, -1])))
    inner_jump = float(np.max(np.abs(np.diff(mix[:, :2000], axis=1))))
    rms = float(np.sqrt(np.mean(mix ** 2)))
    peak = float(np.max(np.abs(mix)))
    print(f"Duration: {DURATION:.1f}s | {BPM:.0f} BPM | {CYCLES} x 8 bars | D major")
    print(f"RMS: {20 * math.log10(max(rms, 1e-9)):.1f} dBFS | Peak: {20 * math.log10(max(peak, 1e-9)):.1f} dBFS")
    print(f"Loop seam jump: {seam_jump:.5f} (inner max near start: {inner_jump:.5f})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
