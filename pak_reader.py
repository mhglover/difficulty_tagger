"""Read a sloppak/feedpak's arrangements without unpacking the pack.

The host's `sloppak.load_song()` resolves the pack's source directory first,
which extracts the WHOLE pack, audio stems included, into the unpack cache.
Scoring only needs a few KB of arrangement JSON per song, so looping a library
through load_song writes a second, decompressed copy of every pack into that
cache (measured at about 23 MB per song, against a 4 GB default cache cap).

This module reads the manifest and each arrangement member straight out of the
pack with the host's `load_manifest()` / `read_member_bytes()` instead, which
is what the host itself recommends for "a part of a song rather than a song
you're about to play". It mirrors load_song's arrangement handling so scores
come out identical:

* `type: drums` entries are skipped. They are never fretted arrangements.
* An entry with neither `file` nor `notation` is skipped.
* An entry with `notation` but no `file` becomes an empty arrangement.
* A missing member or unparseable JSON skips that one arrangement.
* Manifest `name` and `type` override the arrangement JSON.

Two deliberate differences:

* load_song adds a placeholder "Drums" arrangement with no notes for
  drums-only songs. That placeholder would score level 1 from an empty chart,
  so it is not produced here, and such songs are left unrated.
* Arrangement JSON that parses but isn't an object makes load_song fail the
  whole song. Here only that arrangement is skipped.

The host modules are passed in rather than imported, so this stays testable
without the plugin loader.
"""

import json

DRUM_TYPES = ("drums", "drum")

_EMPTY_WIRE = {"notes": [], "chords": [], "anchors": [], "handshapes": [], "templates": []}


def supports_member_reads(sloppak_mod) -> bool:
    """Older feedBack cores lack the single-member reader."""
    return callable(getattr(sloppak_mod, "read_member_bytes", None)) and \
        callable(getattr(sloppak_mod, "load_manifest", None))


def read_arrangements(pak_path, filename, dlc_root, unpack_cache, sloppak_mod, arrangement_from_wire):
    """Return (arrangements, unpacked).

    `unpacked` is True only when the host is too old for member reads and the
    pack had to go through load_song, which extracts it into `unpack_cache`.
    Exceptions from reading the manifest propagate, as load_song's would.
    """
    if not supports_member_reads(sloppak_mod):
        loaded = sloppak_mod.load_song(filename, dlc_root, unpack_cache)
        return list(loaded.song.arrangements), True

    manifest = sloppak_mod.load_manifest(pak_path) or {}
    arrangements = []
    for entry in manifest.get("arrangements", []) or []:
        if not isinstance(entry, dict):
            continue
        entry_type = str(entry.get("type") or "").strip().lower()
        if entry_type in DRUM_TYPES:
            continue

        rel_raw = entry.get("file")
        rel = rel_raw.strip() if isinstance(rel_raw, str) else ""
        notation = entry.get("notation")
        has_notation = isinstance(notation, str) and bool(notation.strip())
        if not rel and not has_notation:
            continue

        if rel:
            raw = sloppak_mod.read_member_bytes(pak_path, rel)
            if raw is None:
                continue
            try:
                data = json.loads(raw)
            except ValueError:  # includes UnicodeDecodeError
                continue
            if not isinstance(data, dict):
                continue
            arr = arrangement_from_wire(data)
        else:
            arr = arrangement_from_wire(dict(_EMPTY_WIRE))

        if entry.get("name"):
            arr.name = str(entry["name"])
        if entry_type:
            arr.type = entry_type
        arrangements.append(arr)
    return arrangements, False
