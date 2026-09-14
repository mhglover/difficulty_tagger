"""Heuristic difficulty scoring for a single Arrangement.

Not derived from any author-assigned tier (RS `Phrase.max_difficulty` is
inconsistent across chart authors and absent entirely on GP imports) --
this walks the chart's own notes/chords/anchors and scores what's actually
there. Weights and reference maxima below are tuning knobs, calibrated by
eye against docs/benchmarks/note_detect_v1/note_detect_benchmark_v1.sloppak
(see module docstring in that benchmark's builder for what each section
isolates).
"""

from dataclasses import dataclass, field

from song import Arrangement, Chord, Note

# Reference maxima: value that normalizes a factor to 100.
REF_DENSITY = 8.0      # peak notes+chords per second
REF_CHORD_FINGERS = 4.0  # avg simultaneously-fretted strings per chord
REF_TECHNIQUE_FRAC = 0.6  # fraction of notes carrying an extra technique
REF_STRETCH_FRETS = 4.0  # avg fret span within a chord

WEIGHTS = {"density": 0.35, "chords": 0.25, "technique": 0.20, "stretch": 0.20}

# score >= threshold bumps level by 1 (starts at 1, caps at 5). Calibrated as the
# 20/40/60/80th score percentiles so the 5 levels come out roughly evenly sized
# rather than clustering in the middle. Re-derive if scored against a very
# differently-skewed library (e.g. all-beginner or all-metal).
BUCKET_THRESHOLDS = [26, 35, 45, 53]

DENSITY_WINDOW_SEC = 2.0


@dataclass
class DifficultyResult:
    level: int
    score: float
    factors: dict = field(default_factory=dict)


def _peak_density(times: list[float], window: float = DENSITY_WINDOW_SEC) -> float:
    if not times:
        return 0.0
    times = sorted(times)
    peak = 0
    left = 0
    for right in range(len(times)):
        while times[right] - times[left] > window:
            left += 1
        peak = max(peak, right - left + 1)
    return peak / window


def _has_technique(n: Note) -> bool:
    return (n.hammer_on or n.pull_off or n.slide_to >= 0 or n.bend > 0
            or n.harmonic or n.harmonic_pinch or n.tap or n.slap
            or n.vibrato or n.tremolo)


def _chord_fret_span(chord: Chord) -> int:
    frets = [n.fret for n in chord.notes if n.fret > 0]
    if len(frets) < 2:
        return 0
    return max(frets) - min(frets)


def score_arrangement(arr: Arrangement) -> DifficultyResult:
    onset_times = [n.time for n in arr.notes] + [c.time for c in arr.chords]
    density = min(100.0, _peak_density(onset_times) / REF_DENSITY * 100.0)

    if arr.chords:
        avg_fretted = sum(sum(1 for n in c.notes if n.fret > 0) for c in arr.chords) / len(arr.chords)
        chord_ratio = len(arr.chords) / (len(arr.chords) + len(arr.notes)) if (arr.chords or arr.notes) else 0.0
        chords = min(100.0, avg_fretted / REF_CHORD_FINGERS * 100.0) * chord_ratio
    else:
        chords = 0.0

    all_notes = list(arr.notes) + [n for c in arr.chords for n in c.notes]
    technique = (min(100.0, sum(_has_technique(n) for n in all_notes) / len(all_notes) / REF_TECHNIQUE_FRAC * 100.0)
                 if all_notes else 0.0)

    stretch = (min(100.0, (sum(_chord_fret_span(c) for c in arr.chords) / len(arr.chords)) / REF_STRETCH_FRETS * 100.0)
               if arr.chords else 0.0)

    factors = {"density": density, "chords": chords, "technique": technique, "stretch": stretch}
    score = sum(factors[k] * w for k, w in WEIGHTS.items())

    return DifficultyResult(level=bucket_score(score), score=score, factors=factors)


def bucket_score(score: float) -> int:
    """Shared by score_arrangement and callers that blend multiple
    arrangements' raw scores (e.g. a preferred-arrangement weighting) before
    bucketing to a level."""
    level = 1
    for t in BUCKET_THRESHOLDS:
        if score >= t:
            level += 1
    return min(level, 5)


if __name__ == "__main__":
    # Reads arrangements via pak_reader instead of unpacking the pack into a
    # temp dir.
    import argparse
    import sys
    import tempfile
    from pathlib import Path

    # feedBack's bundled Python is an embeddable build whose ._pth file keeps the
    # script's own folder off sys.path, so add it for the pak_reader sibling.
    sys.path.insert(0, str(Path(__file__).resolve().parent))

    import sloppak
    from song import arrangement_from_wire

    import pak_reader

    parser = argparse.ArgumentParser(description="Score a sloppak's arrangements for difficulty.")
    parser.add_argument("path", type=Path, help="Path to a .sloppak file or directory")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as unpack_dir:  # only used by older cores
        arrangements, _ = pak_reader.read_arrangements(
            args.path, args.path.name, args.path.parent, Path(unpack_dir), sloppak, arrangement_from_wire)
    for arr in arrangements:
        result = score_arrangement(arr)
        factor_str = ", ".join(f"{k}={v:.0f}" for k, v in result.factors.items())
        print(f"{arr.name:20s} level={result.level}  score={result.score:5.1f}  ({factor_str})")
