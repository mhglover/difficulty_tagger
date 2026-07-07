from difficulty import score_arrangement
from song import Arrangement, Chord, ChordTemplate, Note


def _sparse_arrangement():
    notes = [Note(time=float(i), string=0, fret=2) for i in range(4)]  # 1 note/sec, no technique
    return Arrangement(name="sparse", notes=notes)


def _dense_arrangement():
    templates = [ChordTemplate(name="x", fingers=[1, 2, 3, 4, -1, -1], frets=[1, 2, 3, 4, -1, -1])]
    chords = [
        Chord(
            time=i * 0.1,
            chord_id=0,
            notes=[Note(time=i * 0.1, string=0, fret=1, hammer_on=True),
                   Note(time=i * 0.1, string=1, fret=9, bend=1.0)],
        )
        for i in range(20)  # 200 chords/sec-equivalent, wide fret span, technique-heavy
    ]
    return Arrangement(name="dense", chords=chords, chord_templates=templates)


def test_dense_scores_higher_than_sparse():
    sparse = score_arrangement(_sparse_arrangement())
    dense = score_arrangement(_dense_arrangement())
    assert dense.score > sparse.score
    assert dense.level > sparse.level


def test_empty_arrangement_scores_zero():
    result = score_arrangement(Arrangement(name="empty"))
    assert result.score == 0.0
    assert result.level == 1
