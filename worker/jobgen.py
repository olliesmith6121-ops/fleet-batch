"""Deterministic synthetic-data generation, shared by the worker and the
example-spec generator. Everything here is synthetic: no real data, no
secrets, no personal information ever passes through this repo."""
import random


def blob_for(seed: int, size: int) -> bytes:
    """Deterministic pseudo-random blob of `size` bytes from `seed`."""
    return random.Random(seed).randbytes(size)


def image_bytes(seed: int, width: int, height: int) -> bytes:
    """Deterministic synthetic 'image' as raw RGB bytes (w*h*3).

    A smooth gradient derived from the seed, so different seeds give
    different bytes but the same seed always gives the same image.
    """
    rng = random.Random(seed)
    base_r, base_g, base_b = rng.randrange(256), rng.randrange(256), rng.randrange(256)
    row = bytearray(width * 3)
    out = bytearray(width * height * 3)
    for y in range(height):
        for x in range(width):
            i = x * 3
            row[i] = (base_r + x + y) % 256
            row[i + 1] = (base_g + x * 2) % 256
            row[i + 2] = (base_b + y * 3) % 256
        out[y * width * 3:(y + 1) * width * 3] = row
    return bytes(out)
