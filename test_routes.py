from difficulty import DifficultyResult, bucket_score
from routes import PREFERRED_WEIGHT, song_level


def _r(score):
    return DifficultyResult(level=bucket_score(score), score=score, factors={})


def test_no_preference_takes_hardest_arrangement():
    arr_scores = [("Lead", _r(80)), ("Bass", _r(20))]
    assert song_level(arr_scores, "", bucket_score) == bucket_score(80)


def test_preferred_arrangement_pulls_level_toward_its_own_score():
    # Bass is easy (20), Lead is hard (80); preferring Bass should land at or
    # below the hardest-arrangement result, not just always pick Lead's.
    arr_scores = [("Lead", _r(80)), ("Bass", _r(20))]
    no_pref = song_level(arr_scores, "", bucket_score)
    with_pref = song_level(arr_scores, "Bass", bucket_score)
    assert with_pref <= no_pref
    blended = (PREFERRED_WEIGHT * 20 + 80) / (PREFERRED_WEIGHT + 1.0)
    assert with_pref == bucket_score(blended)


def test_preferred_arrangement_match_is_case_insensitive():
    arr_scores = [("bass", _r(20)), ("Lead", _r(80))]
    assert song_level(arr_scores, "BASS", bucket_score) == song_level(arr_scores, "bass", bucket_score)


def test_preferred_arrangement_absent_falls_back_to_max():
    arr_scores = [("Lead", _r(80)), ("Rhythm", _r(60))]
    assert song_level(arr_scores, "Bass", bucket_score) == bucket_score(80)


def test_empty_arrangements_returns_none():
    assert song_level([], "Lead", bucket_score) is None
