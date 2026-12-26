// Renders the README-mirrored block on tools pages from data/tools.json,
// generated at build time by scripts/fetch_data.py. Curated page content
// stays untouched; this block carries version/intro/features/last push so
// it cannot silently go stale. Private-repo tools (wellwatch) show their
// curated status instead -- no public mirroring is possible there.
(function () {
  var el = document.querySelector('[data-tool-sync]');
  if (!el) return;
  var slug = el.getAttribute('data-tool-sync');
  fetch('../data/tools.json').then(function (r) { return r.json(); }).then(function (data) {
    var t = data.tools && data.tools[slug];
    if (!t) return;
    var html = '<h2>From the README <span style="font-size:var(--font-size-sm);color:var(--text-muted)">(mirrored at build time, ' + data.generated + ')</span></h2>';
    if (!t.mirrored) {
      html += '<p>' + (t.status || '') + '</p><p style="color:var(--text-muted)">This tool lives in a private repository, so there is no public README to mirror; the curated text above is maintained by hand.</p>';
    } else {
      var meta = [];
      if (t.version) meta.push('Version ' + t.version);
      if (t.last_pushed) meta.push('last pushed ' + t.last_pushed);
      if (meta.length) html += '<p><strong>' + meta.join(' · ') + '</strong></p>';
      if (t.intro) html += '<p>' + t.intro + '</p>';
      if (t.features && t.features.length) {
        html += '<ul>' + t.features.map(function (f) { return '<li>' + f + '</li>'; }).join('') + '</ul>';
      }
      html += '<p><a href="' + t.repo_url + '" target="_blank" rel="noopener">Full README on GitHub \u2192</a></p>';
    }
    el.innerHTML = html;
  }).catch(function () { /* curated shell remains; no fake data */ });
})();
