(function () {
    'use strict';

    var PLUGIN_ID = 'difficulty_tagger';
    var API = '/api/plugins/' + PLUGIN_ID;
    var LS_PREFERRED_KEY = 'difficulty_tagger.preferredArrangement';
    var LEVELS = ['1', '2', '3', '4', '5'];
    var installed = false;

    function esc(s) {
        var d = document.createElement('div');
        d.textContent = s == null ? '' : String(s);
        return d.innerHTML;
    }

    function outcomeText(r) {
        if (r.error) return 'error: ' + r.error;
        if (r.skipped) return 'skipped (already rated ' + r.current + ')';
        if (r.previous != null) return 'retagged (was ' + r.previous + ')';
        return 'tagged';
    }

    function statTile(label, value, color) {
        return '<div><div style="font-size:1.4rem; font-weight:700; color:' + color + ';">' + esc(value) + '</div>' +
            '<div style="font-size:0.75rem; color:#9ca3af;">' + esc(label) + '</div></div>';
    }

    function renderLevelStats(levelCounts) {
        var el = document.getElementById('dt-level-stats');
        if (!el || !levelCounts) return;
        el.innerHTML = LEVELS.map(function (lvl) {
            return statTile('Level ' + lvl, levelCounts[lvl] || 0, '#93c5fd');
        }).join('');
    }

    function renderArrangementStats(arrangementCounts) {
        var section = document.getElementById('dt-arrangement-section');
        var el = document.getElementById('dt-arrangement-stats');
        if (!section || !el) return;
        var names = arrangementCounts ? Object.keys(arrangementCounts) : [];
        if (!names.length) {
            section.style.display = 'none';
            return;
        }
        names.sort(function (a, b) { return arrangementCounts[b] - arrangementCounts[a]; });
        el.innerHTML = names.map(function (name) {
            return statTile(name, arrangementCounts[name], '#c4b5fd');
        }).join('');
        section.style.display = '';
    }

    function loadStats() {
        var statsEl = document.getElementById('dt-stats');
        if (!statsEl) return;
        fetch(API + '/stats')
            .then(function (res) { return res.json(); })
            .then(function (data) {
                if (data.error) return;
                // "analyzed" counts every song with a personal rating, including
                // ones you rated by hand, so "Rated" is the accurate label.
                statsEl.innerHTML =
                    statTile('Total paks', data.total, '#e5e7eb') +
                    statTile('Rated', data.analyzed, '#34d399') +
                    statTile('Unrated', data.pending, '#fbbf24');
                renderLevelStats(data.level_counts);
            })
            .catch(function () { /* stats are non-critical, fail silently */ });
    }

    // Case-insensitive match against the select's options; returns the option's
    // exact value, or null when there is no such option.
    function optionValue(select, wanted) {
        if (wanted == null) return null;
        var w = String(wanted).trim().toLowerCase();
        for (var i = 0; i < select.options.length; i++) {
            if (select.options[i].value.toLowerCase() === w) return select.options[i].value;
        }
        return null;
    }

    // Pre-select the arrangement the player set as their feedBack default, or
    // Bass when their instrument is bass. Not saved until they change it, so
    // updating the feedBack setting later still carries through.
    function defaultFromSettings(select, hint, userHasChosen) {
        fetch('/api/settings')
            .then(function (res) { return res.ok ? res.json() : null; })
            .then(function (s) {
                if (!s) return;
                var pick = optionValue(select, s.default_arrangement);
                var source = 'your default arrangement';
                if (!pick && String(s.instrument || '').toLowerCase() === 'bass') {
                    pick = optionValue(select, 'Bass');
                    source = 'your instrument';
                }
                if (!pick) return;
                // Don't override a choice the player made while settings loaded.
                if (userHasChosen()) return;
                select.value = pick;
                if (hint) hint.textContent = '(from ' + source + ')';
            })
            .catch(function () { /* keep "Any (hardest)" */ });
    }

    function install() {
        if (installed) return;
        var btn = document.getElementById('dt-analyze');
        if (!btn) return; // screen.html not mounted yet
        installed = true;

        var overwriteBox = document.getElementById('dt-overwrite');
        var preferredSelect = document.getElementById('dt-preferred');
        var status = document.getElementById('dt-status');
        var tbody = document.getElementById('dt-results');
        var preferredHint = document.getElementById('dt-preferred-hint');

        // A saved choice is honoured even when it is "Any (hardest)" (the empty
        // value, which would otherwise read as unset).
        // With nothing saved, default to the player's own feedBack arrangement.
        var userChose = false;
        var saved = null;
        try { saved = localStorage.getItem(LS_PREFERRED_KEY); } catch (e) { /* localStorage unavailable */ }
        if (saved !== null && optionValue(preferredSelect, saved) !== null) {
            preferredSelect.value = optionValue(preferredSelect, saved);
        } else {
            defaultFromSettings(preferredSelect, preferredHint, function () { return userChose; });
        }

        preferredSelect.addEventListener('change', function () {
            userChose = true;
            if (preferredHint) preferredHint.textContent = '';
            try { localStorage.setItem(LS_PREFERRED_KEY, preferredSelect.value); } catch (e) { /* ignore */ }
        });

        loadStats();

        btn.addEventListener('click', function () {
            btn.disabled = true;
            status.textContent = 'Scanning…';
            tbody.innerHTML = '';
            var qs = 'overwrite=' + (overwriteBox.checked ? 'true' : 'false') +
                '&preferred_arrangement=' + encodeURIComponent(preferredSelect.value);
            fetch(API + '/analyze?' + qs, { method: 'POST' })
                .then(function (res) { return res.json(); })
                .then(function (data) {
                    if (data.error) {
                        status.textContent = 'Error: ' + data.error;
                        return;
                    }
                    status.textContent = 'Scanned ' + data.scanned + ', tagged ' + data.tagged + ', errors ' + data.errors +
                        (data.unpacked ? ', unpacked ' + data.unpacked + ' (older feedBack core)' : '');
                    var rows = data.results.map(function (r) {
                        return '<tr>' +
                            '<td style="padding:4px 8px; border-bottom:1px solid #1f2937;">' + esc(r.filename) + '</td>' +
                            '<td style="padding:4px 8px; border-bottom:1px solid #1f2937;">' + (r.level != null ? r.level : '') + '</td>' +
                            '<td style="padding:4px 8px; border-bottom:1px solid #1f2937;">' + esc(outcomeText(r)) + '</td>' +
                            '</tr>';
                    });
                    tbody.innerHTML = rows.join('');
                    renderArrangementStats(data.arrangement_counts);
                    loadStats();
                })
                .catch(function (e) {
                    status.textContent = 'Request failed: ' + e;
                })
                .finally(function () {
                    btn.disabled = false;
                });
        });
    }

    if (window.feedBack && window.feedBack.on) {
        window.feedBack.on('screen:changed', function (ev) {
            var id = ev && ev.detail && ev.detail.id;
            if (id === 'plugin-' + PLUGIN_ID) install();
        });
    }
    install();
})();
