"""Studio sound library — every sound is synthesized here (no samples, no third-party audio):
paper, card, wood, thread (Karplus-Strong), brass bells, ratchets, music box, pizzicato and felt pad.
"""
import math, wave
import numpy as np
from scipy import signal

SR = 48000
R = np.random.default_rng(2026)


def bp(x, lo, hi, order=2):
    b, a = signal.butter(order, [lo / (SR / 2), min(hi / (SR / 2), 0.99)], 'band')
    return signal.lfilter(b, a, x).astype(np.float32)


def lp(x, f, order=2):
    b, a = signal.butter(order, f / (SR / 2), 'low')
    return signal.lfilter(b, a, x).astype(np.float32)


def hp(x, f, order=2):
    b, a = signal.butter(order, f / (SR / 2), 'high')
    return signal.lfilter(b, a, x).astype(np.float32)


def put(buf, t, x, gain=1.0, pan=0.0):
    N = len(buf)
    i = int(t * SR)
    if i >= N or len(x) == 0:
        return
    if i < 0:
        x = x[-i:]
        i = 0
    x = x[:N - i] * gain
    l = math.cos((pan + 1) * math.pi / 4)
    r = math.sin((pan + 1) * math.pi / 4)
    buf[i:i + len(x), 0] += x * l * 1.414
    buf[i:i + len(x), 1] += x * r * 1.414


def env_exp(n, tau):
    return np.exp(-np.arange(n) / (tau * SR)).astype(np.float32)


def noise(dur):
    return R.standard_normal(int(dur * SR)).astype(np.float32)


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


# ------------------------------------------------------------------ instruments
def music_box(m, vel=1.0, dur=2.6):
    f = mtof(m)
    n = int(dur * SR)
    tt = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    for mult, amp, tau in [(1, 1.0, 1.1), (2.0, 0.28, 0.5), (3.98, 0.20, 0.22), (6.3, 0.08, 0.10), (9.1, 0.04, 0.05)]:
        out += amp * np.sin(2 * np.pi * f * mult * tt + R.random() * 6) * np.exp(-tt / tau * (1 + f / 2500))
    click = bp(noise(0.01), 2500, 9000) * env_exp(int(0.01 * SR), 0.002) * 0.25
    out[:len(click)] += click
    att = np.minimum(1, tt / 0.002)
    return out * att * vel * 0.22


def pizz(m, vel=1.0, dur=0.9):
    f = mtof(m)
    n = int(dur * SR)
    p = max(2, int(SR / f))
    buf = R.standard_normal(p).astype(np.float32)
    buf = lp(buf, min(4000, f * 6))
    out = np.zeros(n, np.float32)
    for i in range(n):
        j = i % p
        v = buf[j]
        buf[j] = 0.5 * (v + buf[(j + 1) % p]) * 0.994
        out[i] = v
    out = lp(out, 2600)
    return out * env_exp(n, 0.35) * vel * 0.30


def pad(ms, dur, vel=1.0, att=1.2, rel=1.5):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    for m in ms:
        f = mtof(m)
        for det in (-0.12, 0.0, 0.11):
            ff = f * 2 ** (det / 12)
            out += np.sin(2 * np.pi * ff * tt + R.random() * 6) * 0.5 + 0.12 * np.sin(4 * np.pi * ff * tt)
    out = lp(out, 1400)
    e = np.minimum(1, tt / att) * np.minimum(1, (dur - tt) / rel).clip(0, 1)
    trem = 1 + 0.06 * np.sin(2 * np.pi * 4.6 * tt)
    return out * e * trem * vel * 0.035 / max(1, len(ms) ** 0.5)


def bell(f, vel=1.0, dur=1.6):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    for mult, amp, tau in [(1, 1, 0.9), (2.76, 0.5, 0.4), (5.4, 0.25, 0.18), (8.93, 0.12, 0.08)]:
        out += amp * np.sin(2 * np.pi * f * mult * tt) * np.exp(-tt / tau)
    return out * vel * 0.12


def ks(f, dur=0.6, damp=0.996, bright=6000):
    n = int(dur * SR)
    p = max(2, int(SR / f))
    buf = lp(R.standard_normal(p).astype(np.float32), bright)
    out = np.zeros(n, np.float32)
    for i in range(n):
        j = i % p
        v = buf[j]
        buf[j] = 0.5 * (v + buf[(j + 1) % p]) * damp
        out[i] = v
    return out


def tap(freq=1100, vel=1.0, dur=0.08, noise_amt=0.6):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * freq * tt * (1 + 0.02 * np.exp(-tt / 0.01))) * np.exp(-tt / 0.018)
    x += noise_amt * bp(noise(dur), freq * 0.7, freq * 3) * np.exp(-tt / 0.006)
    return x.astype(np.float32) * vel * 0.35


def click(vel=1.0, lo=2500, hi=9000):
    n = int(0.012 * SR)
    return bp(noise(0.012), lo, hi) * env_exp(n, 0.0018) * vel * 0.6


def thud(vel=1.0):
    n = int(0.35 * SR)
    tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * (70 + 40 * np.exp(-tt / 0.03)) * tt) * np.exp(-tt / 0.09)
    x += 0.7 * lp(noise(0.35), 500) * np.exp(-tt / 0.04)
    x += 0.3 * bp(noise(0.35), 800, 3000) * np.exp(-tt / 0.012)
    return x.astype(np.float32) * vel * 0.6


def crumple(dur=0.5, vel=1.0, density=260):
    n = int(dur * SR)
    x = np.zeros(n, np.float32)
    k = int(density * dur)
    for _ in range(k):
        i = int(R.random() * (n - 400))
        L = int(60 + R.random() * 300)
        x[i:i + L] += R.standard_normal(L).astype(np.float32) * np.exp(-np.arange(L) / (L * 0.25)) * (0.3 + R.random())
    x = bp(x, 900, 9000)
    tt = np.arange(n) / n
    return x * np.sin(np.pi * tt) ** 0.6 * vel * 0.5


def rustle(dur=0.4, vel=1.0, lo=1200, hi=7000):
    n = int(dur * SR)
    x = bp(noise(dur), lo, hi) * (0.4 + 0.6 * lp(np.abs(noise(dur)), 30) * 3)
    tt = np.arange(n) / n
    return x * np.sin(np.pi * tt) ** 1.5 * vel * 0.25


def whoosh(dur=0.4, vel=1.0, f0=500, f1=2500):
    n = int(dur * SR)
    x = noise(dur)
    seg = 256
    out = np.zeros(n, np.float32)
    zi = None
    for s in range(0, n, seg):
        u = s / n
        fc = f0 + (f1 - f0) * math.sin(math.pi * u * 0.5)
        b, a = signal.butter(2, [fc * 0.6 / (SR / 2), min(0.99, fc * 1.6 / (SR / 2))], 'band')
        if zi is None:
            zi = signal.lfilter_zi(b, a) * 0
        out[s:s + seg], zi = signal.lfilter(b, a, x[s:s + seg], zi=zi)
    tt = np.arange(n) / n
    return out * np.sin(np.pi * tt) ** 1.2 * vel * 0.5


def creak(dur=0.5, vel=1.0, f0=45, f1=70, band=(500, 1800)):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    rate = f0 + (f1 - f0) * tt / dur + 8 * np.sin(2 * np.pi * 3 * tt)
    ph = np.cumsum(rate / SR)
    pulses = ((ph % 1) < 0.08).astype(np.float32) * (0.6 + 0.4 * R.random(n))
    x = bp(pulses, *band) + 0.3 * bp(noise(dur), band[0], band[1]) * 0.2
    e = np.sin(np.pi * tt / dur) ** 0.8
    return x * e * vel * 0.4


def reverb(x, secs=1.6, wet=0.3, damp=3000):
    n = int(secs * SR)
    ir = R.standard_normal((n, 2)).astype(np.float32) * np.exp(-np.arange(n) / (secs * SR / 6.5))[:, None]
    ir[:, 0] = lp(ir[:, 0], damp)
    ir[:, 1] = lp(ir[:, 1], damp)
    ir /= np.sqrt((ir ** 2).sum(0, keepdims=True))
    y = np.stack([signal.fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in range(2)], 1)
    return x * (1 - wet) + y * wet * 2.2






def scr_pan(x_world, camcx, zoom):
    return float(np.clip((x_world - camcx) * zoom / 960, -0.8, 0.8))


def write_wav(path, mix):
    mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.9
    mix = np.tanh(mix * 1.4) / np.tanh(1.4)
    mix = mix / np.max(np.abs(mix)) * 0.89
    out = (mix * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(out.tobytes())
