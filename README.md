# Difficulty Tagger

A [FeedBack](https://github.com/got-feedback/feedBack) plugin that scores every `.sloppak`/`.feedpak` in your DLC library for difficulty (note density, chord complexity, technique density, fret stretch) and seeds your personal difficulty rating with the result — so you don't have to manually rate hundreds of songs by hand.

## Install

Clone into your feedBack install's `plugins/` directory:

```
git clone https://github.com/mhglover/feedBack-plugin-difficulty-tagger.git plugins/difficulty_tagger
```

Restart the server. A "Difficulty Tagger" entry appears in the nav.

## Use

Open the plugin screen and click **Analyze Library**. It scans your whole DLC tree, scores each arrangement, and writes the hardest arrangement's level (1-5) into the song's personal difficulty rating — but only for songs that don't already have one. Tick **Overwrite existing ratings** to re-score everything (e.g. after the scoring weights change).

## How scoring works

See [difficulty.py](difficulty.py) — four factors (peak note density, chord complexity, technique density, fret stretch), each normalized 0-100, combined with fixed weights, then bucketed into a 1-5 level. The bucket thresholds are calibrated from percentiles of a real ~700-song mixed library; they're tuning knobs at the top of the file, not fixed constants — re-derive them if your library's difficulty spread looks very different from the reference.

## License

AGPL-3.0-only, matching FeedBack core. See [LICENSE](LICENSE).
