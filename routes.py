"""
Difficulty Tagger plugin — routes.py

Scans the DLC library's .sloppak/.feedpak paks, scores each arrangement with
this plugin's own difficulty.py chart-analysis heuristic, and seeds the
per-song personal difficulty rating (song_user_meta.user_difficulty). By
default the hardest arrangement sets the rating; picking a preferred
arrangement (e.g. "Bass") weights that arrangement's own score more heavily
instead of always taking the hardest one regardless of what you actually
play. Never overwrites a rating you've set yourself unless you tick
"overwrite" — this only fills in what's currently unset.

Arrangements are read straight out of each pack via pak_reader.py rather than
load_song(), which would unpack every pack into the cache.
"""

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import JSONResponse

import sloppak as sloppak_mod
from sloppak import is_sloppak
from song import arrangement_from_wire

# How many times a preferred arrangement's score counts vs. the hardest of
# the rest, when blending toward a song-level score. 2.0 = preferred counts
# double; the other arrangements still get one vote via their max, so a
# wildly harder Lead chart can still nudge a Bass-preferred rating up.
PREFERRED_WEIGHT = 2.0


def _iter_pak_paths(root: Path):
    """Recurse into a DLC tree, yielding sloppak/feedpak entries (file or
    directory form). Mirrors folder_library's walk: a match is never
    descended into, since its "children" are the pack's internal files, not
    more songs."""
    try:
        entries = sorted(root.iterdir(), key=lambda p: p.name.lower())
    except (PermissionError, OSError):
        return
    for entry in entries:
        if entry.name.startswith("."):
            continue
        if is_sloppak(entry):
            yield entry
        elif entry.is_dir():
            yield from _iter_pak_paths(entry)


def song_level(arr_scores: list[tuple[str, object]], preferred: str, bucket_score) -> int | None:
    """arr_scores: [(arrangement_name, DifficultyResult), ...] for one song.
    Falls back to plain max-across-arrangements when no preference is set or
    the song doesn't have that arrangement. `bucket_score` is
    difficulty.bucket_score, passed in rather than imported so this stays
    testable without going through the plugin-loader sibling machinery."""
    if not arr_scores:
        return None
    if preferred:
        pref = preferred.strip().lower()
        pref_scores = [r.score for name, r in arr_scores if name.strip().lower() == pref]
        if pref_scores:
            other_scores = [r.score for name, r in arr_scores if name.strip().lower() != pref]
            pref_score = max(pref_scores)
            other_score = max(other_scores) if other_scores else pref_score
            blended = (PREFERRED_WEIGHT * pref_score + other_score) / (PREFERRED_WEIGHT + 1.0)
            return bucket_score(blended)
    return max(r.level for _, r in arr_scores)


def setup(app, context):
    log = context["log"]
    meta_db = context["meta_db"]
    difficulty_mod = context["load_sibling"]("difficulty")
    pak_reader = context["load_sibling"]("pak_reader")
    score_arrangement = difficulty_mod.score_arrangement
    bucket_score = difficulty_mod.bucket_score
    if not pak_reader.supports_member_reads(sloppak_mod):
        log.warning("difficulty_tagger: this feedBack core can't read single pack members; "
                    "analysis will unpack each pack into the cache")
    router = APIRouter(prefix="/api/plugins/difficulty_tagger")

    def _dlc_root() -> Path | None:
        try:
            dlc = context["get_dlc_dir"]()
            return Path(dlc) if dlc else None
        except Exception:
            return None

    @router.get("/stats")
    def stats():
        dlc = _dlc_root()
        if not dlc or not dlc.exists():
            return JSONResponse({"error": "DLC directory not found"}, status_code=500)
        # Filename-only walk — no unzip/parse, so this is cheap enough to run
        # on every screen load (unlike /analyze, which opens every pak).
        filenames = ["/".join(p.relative_to(dlc).parts) for p in _iter_pak_paths(dlc)]
        analyzed = 0
        level_counts = {"1": 0, "2": 0, "3": 0, "4": 0, "5": 0}
        CHUNK = 500  # stay well under SQLite's default IN(...) parameter cap
        for i in range(0, len(filenames), CHUNK):
            for level in meta_db.user_meta_map(filenames[i:i + CHUNK]).values():
                analyzed += 1
                key = str(level)
                if key in level_counts:
                    level_counts[key] += 1
        return JSONResponse({
            "total": len(filenames), "analyzed": analyzed, "pending": len(filenames) - analyzed,
            "level_counts": level_counts,
        })

    @router.post("/analyze")
    def analyze(overwrite: bool = False, preferred_arrangement: str = ""):
        dlc = _dlc_root()
        if not dlc or not dlc.exists():
            return JSONResponse({"error": "DLC directory not found"}, status_code=500)
        unpack_cache = Path(context["get_sloppak_cache_dir"]())

        results = []
        # Arrangement-name composition of the library — only knowable by
        # actually opening each pak, so this is a byproduct of a real scan
        # rather than something /stats (cheap, filename-only) can offer.
        arrangement_counts: dict[str, int] = {}
        unpacked = 0  # packs that had to be extracted (older cores only)
        for pak_path in _iter_pak_paths(dlc):
            filename = "/".join(pak_path.relative_to(dlc).parts)
            try:
                arrangements, was_unpacked = pak_reader.read_arrangements(
                    pak_path, filename, dlc, unpack_cache, sloppak_mod, arrangement_from_wire)
                unpacked += was_unpacked
                arr_scores = [(arr.name, score_arrangement(arr)) for arr in arrangements]
            except Exception as e:
                log.warning("difficulty_tagger: failed to score %s: %s", filename, e)
                results.append({"filename": filename, "error": str(e)})
                continue
            for name, _ in arr_scores:
                arrangement_counts[name] = arrangement_counts.get(name, 0) + 1
            level = song_level(arr_scores, preferred_arrangement, bucket_score)
            if level is None:
                continue
            current = meta_db.get_song_user_meta(filename).get("user_difficulty")
            if current is not None and not overwrite:
                results.append({"filename": filename, "level": level, "current": current, "skipped": True})
                continue
            meta_db.set_song_user_meta(filename, user_difficulty=level)
            results.append({"filename": filename, "level": level, "previous": current})

        tagged = sum(1 for r in results if "level" in r and not r.get("skipped"))
        errors = sum(1 for r in results if "error" in r)
        return JSONResponse({
            "scanned": len(results), "tagged": tagged, "errors": errors, "results": results,
            "arrangement_counts": arrangement_counts, "unpacked": unpacked,
        })

    app.include_router(router)
    log.info("difficulty_tagger routes registered")
