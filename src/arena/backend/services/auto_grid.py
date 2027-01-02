import numpy as np
from src.arena.schemas.protocol import MapAnalysis, Box


def axis(values):
    # Absolute edge energy, normalized separately for each overlap.
    energy = np.abs(np.diff(values, prepend=values[0]))
    centered = energy - energy.mean()
    n = len(values)
    if n < 48 or centered.std() < 0.8:
        return None
    spectrum = np.fft.rfft(centered, 2 * n)
    corr = np.fft.irfft(spectrum * spectrum.conj(), 2 * n)[:n]
    sums = np.r_[0, np.cumsum(centered**2)]
    lag = np.arange(12, min(512, n // 3) + 1)
    scores = corr[lag] / np.sqrt(np.maximum(1, sums[n - lag] * (sums[n] - sums[lag])))
    peak = scores.max()
    if peak < 0.42:
        return None
    period = int(lag[np.flatnonzero(scores >= peak * 0.95)[0]])
    profile = np.bincount(np.arange(n) % period, weights=energy)
    phase = int(profile.argmax())
    concentration = (
        sum(profile[(phase + i) % period] for i in (-1, 0, 1)) / profile.sum()
    )
    return period, phase, float(min(1, peak) * min(1, concentration * 3))


def analyze(mid, image):
    gray = np.asarray(image.convert("L"))
    axes = [axis(gray.mean(axis=i)) for i in (0, 1)]
    w, h = image.size
    result = MapAnalysis(
        map_id=mid,
        width=w,
        height=h,
        confidence=0,
        cell_size_px=None,
        offset_x=0,
        offset_y=0,
        cols=0,
        rows=0,
        suggested_crop_box=None,
    )
    if not all(axes):
        return result
    (size, x, a), (other, y, b) = axes
    if size != other or min(a, b) < 0.45:
        return result
    cols, rows = (w - x) // size, (h - y) // size
    return MapAnalysis(
        map_id=mid,
        width=w,
        height=h,
        confidence=min(a, b),
        cell_size_px=size,
        offset_x=x + size / 2,
        offset_y=y + size / 2,
        cols=cols,
        rows=rows,
        suggested_crop_box=Box(
            left=x, top=y, right=x + cols * size, bottom=y + rows * size
        ),
    )
