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
                statsEl.innerHTML =
                    statTile('Total paks', data.total, '#e5e7eb') +
                    statTile('Analyzed', data.analyzed, '#34d399') +
                    statTile('Pending', data.pending, '#fbbf24');
                renderLevelStats(data.level_counts);
            })
            .catch(function () { /* stats are non-critical, fail silently */ });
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

        try {
            var saved = localStorage.getItem(LS_PREFERRED_KEY);
            if (saved) preferredSelect.value = saved;
        } catch (e) { /* localStorage unavailable — fall back to the default option */ }

        preferredSelect.addEventListener('change', function () {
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
                    status.textContent = 'Scanned ' + data.scanned + ', tagged ' + data.tagged + ', errors ' + data.errors;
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
