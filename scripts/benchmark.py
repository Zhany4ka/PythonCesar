"""Measure encryption throughput and brute-force ranking time.

Usage (from any directory)::

    python scripts/benchmark.py [--size CHARS] [--repeat N]

The reported timings are the best of ``--repeat`` runs on this machine; they
are meant for comparing changes, not as absolute performance guarantees.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from caesar import CaesarCipher  # noqa: E402
from caesar.scoring import rank_candidates  # noqa: E402

SAMPLE_EU = (
    "The old lighthouse keeper climbed the narrow stairs every evening and lit the lamp. "
    "Ships passing near the rocky coast depended on that steady beam to find their way "
    "safely into the harbour before the storm arrived. "
)

SAMPLE_RU = (
    "Каждое утро старый мастер открывал маленькую лавку на углу площади. "
    "Он чинил часы, которые приносили жители соседних домов, и любил "
    "рассказывать истории о далёких городах и странах, где ему так и не "
    "довелось побывать. "
)


def positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected a positive integer, got {value!r}") from None
    if number < 1:
        raise argparse.ArgumentTypeError("value must be at least 1")
    return number


def build_text(sample: str, size: int) -> str:
    copies = -(-size // len(sample))
    return (sample * copies)[:size]


def best_time(action, repeat: int) -> float:
    best = float("inf")
    for _ in range(repeat):
        started = time.perf_counter()
        action()
        best = min(best, time.perf_counter() - started)
    return best


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Benchmark the Caesar cipher toolkit.",
    )
    parser.add_argument(
        "--size",
        type=positive_int,
        default=200_000,
        metavar="CHARS",
        help="Length of the generated text in characters. Default: 200000.",
    )
    parser.add_argument(
        "--repeat",
        type=positive_int,
        default=3,
        metavar="N",
        help="Number of timed runs per measurement; the best one is reported. Default: 3.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    print(
        f"Benchmark: {args.size} characters, best of {args.repeat} run(s)",
        flush=True,
    )
    for lang, sample in (("EU", SAMPLE_EU), ("RU", SAMPLE_RU)):
        text = build_text(sample, args.size)
        cipher = CaesarCipher(lang)
        ciphertext = cipher.encrypt(text, 7)

        encrypt_seconds = best_time(lambda: cipher.encrypt(text, 7), args.repeat)
        decrypt_seconds = best_time(lambda: cipher.decrypt(ciphertext, 7), args.repeat)
        rank_seconds = best_time(lambda: rank_candidates(cipher, ciphertext), args.repeat)

        print(
            f"encrypt ({lang}, {len(text)} chars): "
            f"{encrypt_seconds * 1000:.2f} ms, "
            f"{len(text) / encrypt_seconds / 1_000_000:.2f} Mchars/s",
            flush=True,
        )
        print(
            f"decrypt ({lang}, {len(text)} chars): "
            f"{decrypt_seconds * 1000:.2f} ms, "
            f"{len(text) / decrypt_seconds / 1_000_000:.2f} Mchars/s",
            flush=True,
        )
        print(
            f"rank_candidates ({lang}, {cipher.n} shifts): "
            f"{rank_seconds * 1000:.2f} ms",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
