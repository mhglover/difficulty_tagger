# Difficulty Tagger

A [FeedBack](https://github.com/got-feedback/feedBack) plugin that scores every `.sloppak`/`.feedpak` in your DLC library for difficulty (note density, chord complexity, technique density, fret stretch) and seeds your personal difficulty rating with the result — so you don't have to manually rate hundreds of songs by hand.

## Install

1. In feedBack, open **Plugins**.
2. Under **Install Plugin**, paste this repository's URL and click **Install**:

   ```
   https://github.com/mhglover/difficulty_tagger.git
   ```

3. Restart feedBack. A "Difficulty Tagger" entry appears in the nav.

To install by hand instead, clone into your plugins folder. On the Windows desktop app that's `%APPDATA%\feedback-desktop\plugins\`:

```
git clone https://github.com/mhglover/difficulty_tagger.git difficulty_tagger
```

## Use

Open the plugin screen and click **Analyze Library**. It scans your whole DLC tree, scores each arrangement, and writes a level (1-5) into each song's personal difficulty rating — but only for songs that don't already have one. Tick **Overwrite existing ratings** to re-score everything (e.g. after the scoring weights change).

**Preferred arrangement** decides which part the rating follows:

- **Any (hardest)** takes the hardest arrangement in the song.
- Picking one, for example **Bass**, counts that arrangement double against the hardest of the rest. A much harder Lead chart can still nudge a song up, but a bass player's ratings follow the bass part.

Until you pick one yourself, the dropdown starts on your feedBack **default arrangement**, or **Bass** if your instrument is bass. Your choice is remembered, including **Any (hardest)**.

A full scan reads only each song's arrangement data straight out of the pack. On a 367-song library it takes about half a minute and writes nothing to feedBack's song cache.

## How scoring works

See [difficulty.py](difficulty.py) — four factors (peak note density, chord complexity, technique density, fret stretch), each normalized 0-100, combined with fixed weights, then bucketed into a 1-5 level. The bucket thresholds are calibrated from percentiles of a real ~700-song mixed library; they're tuning knobs at the top of the file, not fixed constants — re-derive them if your library's difficulty spread looks very different from the reference.

To score one pack from the command line, run this from the plugin folder with feedBack's `lib` folder on `PYTHONPATH`:

```
python difficulty.py path/to/song.sloppak
```

## Running the tests

The tests import feedBack's own `song` and `sloppak` modules. `conftest.py` finds them in this order:

1. the `FEEDBACK_LIB` environment variable, pointing at feedBack's `lib` folder,
2. `../../lib`, when the plugin sits inside a feedBack source checkout,
3. the default Windows desktop install, `C:\Program Files\feedback\current\resources\slopsmith\lib`.

Then run `pytest` from the plugin folder.

## License

AGPL-3.0-only, matching FeedBack core. See [LICENSE](LICENSE).
