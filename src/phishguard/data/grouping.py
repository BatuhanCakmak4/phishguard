"""Near-duplicate grouping, so copies of one campaign never land in two different splits."""

from __future__ import annotations

import zlib

import numpy as np

_PRIME = (1 << 31) - 1
_PERMUTATIONS, _BANDS = 32, 8
_SHINGLE = 4
_rng = np.random.default_rng(7)
_A = _rng.integers(1, _PRIME, _PERMUTATIONS, dtype=np.int64)
_B = _rng.integers(0, _PRIME, _PERMUTATIONS, dtype=np.int64)


def minhash(words: list[str]) -> tuple[int, ...]:
    """MinHash signature over 4-word shingles; similar texts get similar signatures."""
    words = words[:1500]
    count = max(1, len(words) - _SHINGLE + 1)
    shingles = {zlib.crc32(" ".join(words[i : i + _SHINGLE]).encode()) % _PRIME for i in range(count)}
    values = np.fromiter(shingles, dtype=np.int64)
    return tuple(int(v) for v in ((values[:, None] * _A + _B) % _PRIME).min(axis=0))


def group_near_duplicates(signatures: list[tuple[int, ...]]) -> np.ndarray:
    """Union-find over LSH bands. Texts sharing any band of 4 hashes join the same group."""
    parent = list(range(len(signatures)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    rows = _PERMUTATIONS // _BANDS
    for band in range(_BANDS):
        buckets: dict[tuple[int, ...], int] = {}
        for i, signature in enumerate(signatures):
            first = buckets.setdefault(signature[band * rows : (band + 1) * rows], i)
            a, b = find(first), find(i)
            if a != b:
                parent[max(a, b)] = min(a, b)
    return np.array([find(i) for i in range(len(signatures))])
