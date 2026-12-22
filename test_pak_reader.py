"""Tests for pak_reader."""

import json

from song import arrangement_from_wire

import pak_reader


class FakeSloppak:
    """Stands in for the host `sloppak` module."""

    def __init__(self, manifest, members):
        self.manifest = manifest
        self.members = members
        self.load_song_calls = 0

    def load_manifest(self, path):
        return self.manifest

    def read_member_bytes(self, path, rel):
        return self.members.get(rel)

    def load_song(self, filename, dlc_root, unpack_cache):
        self.load_song_calls += 1
        raise AssertionError("load_song must not be called when member reads are available")


class OldCoreSloppak:
    """A host without read_member_bytes, so the reader must fall back."""

    def __init__(self, arrangements):
        self._arrangements = arrangements
        self.load_song_calls = 0

    def load_song(self, filename, dlc_root, unpack_cache):
        self.load_song_calls += 1

        class _Song:
            arrangements = self._arrangements

        class _Loaded:
            song = _Song()

        return _Loaded()


def _wire(notes=1):
    return json.dumps({
        "name": "from-json",
        "notes": [{"time": float(i), "string": 0, "fret": 3} for i in range(notes)],
        "chords": [], "anchors": [], "handshapes": [], "templates": [],
    }).encode("utf-8")


def _read(fake):
    return pak_reader.read_arrangements("pack.sloppak", "pack.sloppak", "dlc", "cache", fake, arrangement_from_wire)


def test_reads_members_and_applies_manifest_name():
    fake = FakeSloppak(
        {"arrangements": [{"file": "arrangements/bass.json", "name": "Bass"}]},
        {"arrangements/bass.json": _wire(notes=4)},
    )
    arrangements, unpacked = _read(fake)
    assert unpacked is False
    assert fake.load_song_calls == 0
    assert [a.name for a in arrangements] == ["Bass"]
    assert len(arrangements[0].notes) == 4


def test_keeps_json_name_when_manifest_has_none():
    fake = FakeSloppak({"arrangements": [{"file": "a.json"}]}, {"a.json": _wire()})
    arrangements, _ = _read(fake)
    assert arrangements[0].name == "from-json"


def test_skips_drums_entries():
    fake = FakeSloppak(
        {"arrangements": [
            {"file": "drums.json", "type": "drums", "name": "Drums"},
            {"file": "lead.json", "name": "Lead"},
        ]},
        {"drums.json": _wire(), "lead.json": _wire()},
    )
    arrangements, _ = _read(fake)
    assert [a.name for a in arrangements] == ["Lead"]


def test_skips_missing_member_and_bad_json():
    fake = FakeSloppak(
        {"arrangements": [
            {"file": "missing.json", "name": "Gone"},
            {"file": "broken.json", "name": "Broken"},
            {"file": "list.json", "name": "NotAnObject"},
            {"file": "ok.json", "name": "Rhythm"},
        ]},
        {"broken.json": b"{not json", "list.json": b"[1, 2]", "ok.json": _wire()},
    )
    arrangements, _ = _read(fake)
    assert [a.name for a in arrangements] == ["Rhythm"]


def test_notation_only_entry_becomes_empty_arrangement():
    # load_song builds an empty arrangement for these, so the reader does too.
    fake = FakeSloppak({"arrangements": [{"notation": "notation/lead.json", "name": "Lead"}]}, {})
    arrangements, _ = _read(fake)
    assert [a.name for a in arrangements] == ["Lead"]
    assert arrangements[0].notes == [] and arrangements[0].chords == []


def test_entry_without_file_or_notation_is_skipped():
    fake = FakeSloppak({"arrangements": [{"name": "Nothing"}, "not-a-dict"]}, {})
    arrangements, _ = _read(fake)
    assert arrangements == []


def test_falls_back_to_load_song_on_old_cores():
    old = OldCoreSloppak(arrangements=["sentinel"])
    arrangements, unpacked = _read(old)
    assert unpacked is True
    assert old.load_song_calls == 1
    assert arrangements == ["sentinel"]
