"""Easing as pure functions of t in [0, 1]. Every move has a start, an ease and a rest; nothing starts or stops linearly."""
import math


def clamp01(t):
    return 0.0 if t < 0 else 1.0 if t > 1 else t


def smooth(t):
    t = clamp01(t)
    return t * t * (3 - 2 * t)


def ease_out(t, p=3):
    return 1 - (1 - clamp01(t)) ** p


def ease_in(t, p=3):
    return clamp01(t) ** p


def drift(t, k=0.5):
    """Never-resting move for cameras: blend of linear travel and smoothstep, so velocity is never zero."""
    t = clamp01(t)
    return k * t + (1 - k) * smooth(t)


def overshoot(t, amp=0.25, freq=2.2, decay=5.0):
    """0 -> 1 with a damped bounce past 1 (settle)."""
    t = clamp01(t)
    return 1 - math.exp(-decay * t) * math.cos(freq * 2 * math.pi * t) * (1 - t) if t < 1 else 1.0


def lerp(a, b, t):
    return a + (b - a) * t


def lerp3(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))
