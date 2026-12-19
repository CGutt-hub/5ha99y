// Loads shared header/footer into static tool pages and wires up
// theme toggle, dropdown and year AFTER insertion (scripts inside
// innerHTML do not execute, so footer.html must not carry behaviour).
(function () {
    // Cache-busting: reuse the ?v= version this script was loaded with
    // (set in the tool pages) so header/footer never come from a stale cache.
    var version = '';
    try {
        var src = (document.currentScript && document.currentScript.src) || '';
        var m = src.match(/[?&]v=([^&]+)/);
        if (m) version = '?v=' + m[1];
    } catch (e) {}
    function initChrome() {
        var year = document.querySelector('.current-year');
        if (year) year.textContent = new Date().getFullYear();
        var html = document.documentElement;
        if (!html.getAttribute('data-theme')) {
            var saved = null;
            try { saved = localStorage.getItem('theme'); } catch (e) {}
            html.setAttribute('data-theme', saved || (window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark'));
        }
        var toggle = document.getElementById('theme-toggle');
        var icon = document.querySelector('.theme-icon');
        function paint() { if (icon) icon.textContent = html.getAttribute('data-theme') === 'dark' ? '☀️' : '🌙'; }
        paint();
        if (toggle && !toggle.dataset.wired) {
            toggle.dataset.wired = '1';
            toggle.addEventListener('click', function () {
                var next = html.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
                html.setAttribute('data-theme', next);
                try { localStorage.setItem('theme', next); } catch (e) {}
                paint();
            });
        }
        var navToggle = document.querySelector('.nav-toggle');
        var mainNav = document.getElementById('main-nav');
        if (navToggle && mainNav && !navToggle.dataset.wired) {
            navToggle.dataset.wired = '1';
            navToggle.addEventListener('click', function () {
                var open = mainNav.classList.toggle('open');
                navToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
                navToggle.textContent = open ? '✕' : '☰';
            });
        }
        document.querySelectorAll('.nav-dropdown').forEach(function (dropdown) {
            var trigger = dropdown.querySelector('.dropdown-trigger');
            if (!trigger || trigger.dataset.wired) return;
            trigger.dataset.wired = '1';
            trigger.addEventListener('click', function (e) {
                e.preventDefault(); e.stopPropagation();
                document.querySelectorAll('.nav-dropdown').forEach(function (o) { if (o !== dropdown) o.classList.remove('active'); });
                dropdown.classList.toggle('active');
            });
        });
        document.addEventListener('click', function (e) {
            if (!e.target.closest('.nav-dropdown')) {
                document.querySelectorAll('.nav-dropdown').forEach(function (d) { d.classList.remove('active'); });
            }
        });
    }
    function load(url, id) {
        var el = document.getElementById(id);
        if (!el) return Promise.resolve();
        return fetch(url).then(function (r) {
            if (!r.ok) throw new Error('HTTP ' + r.status);
            return r.text();
        }).then(function (html) { el.innerHTML = html; }).catch(function (err) {
            console.warn('Failed to load ' + url + ':', err);
        });
    }
    Promise.all([load('../header.html' + version, 'header-placeholder'), load('../footer.html' + version, 'footer-placeholder')]).then(initChrome);
})();
