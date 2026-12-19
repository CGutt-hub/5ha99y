// Theme switching functionality (initial theme is set inline in <head>
// before first paint to avoid a flash; this wires up the toggle button).
(function () {
    var themeToggle = document.getElementById('theme-toggle');
    var themeIcon = document.querySelector('.theme-icon');
    var html = document.documentElement;
    if (!themeToggle || !themeIcon) return;

    function updateThemeIcon(theme) {
        themeIcon.textContent = theme === 'dark' ? '☀️' : '🌙';
    }

    updateThemeIcon(html.getAttribute('data-theme') || 'dark');

    themeToggle.addEventListener('click', function () {
        var currentTheme = html.getAttribute('data-theme');
        var newTheme = currentTheme === 'dark' ? 'light' : 'dark';
        html.setAttribute('data-theme', newTheme);
        try { localStorage.setItem('theme', newTheme); } catch (e) {}
        updateThemeIcon(newTheme);
    });
})();
