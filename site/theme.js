/* Light or dark for works.html and manual.html: runs before the page is drawn, remembered on this device (key sc_theme), dark when nothing is chosen. */
(function () {
  var R = document.documentElement, K = 'sc_theme', v = '';
  try { v = localStorage.getItem(K) || ''; } catch (e) {}
  function paint() {
    var l = R.getAttribute('data-theme') === 'light', b = document.getElementById('thBtn'), t = l ? 'Switch to dark' : 'Switch to light';
    if (b) { b.title = t; b.setAttribute('aria-label', t); }
  }
  function set(l) { if (l) R.setAttribute('data-theme', 'light'); else R.removeAttribute('data-theme'); paint(); }
  set(v === 'light');
  window.themeFlip = function () { var l = R.getAttribute('data-theme') !== 'light'; set(l); try { localStorage.setItem(K, l ? 'light' : 'dark'); } catch (e) {} };
  document.addEventListener('DOMContentLoaded', paint);
  window.addEventListener('storage', function (e) { if (e.key === K) set(e.newValue === 'light'); });
})();
/* The height of the header, for the ← button that floats under it. Called right after the header. */
function hdrH() {
  var h = document.querySelector('header'), v = 0, f = function () { var n = h.offsetHeight; if (n && n !== v) document.documentElement.style.setProperty('--hh', (v = n) + 'px'); };
  f(); if (window.ResizeObserver) new ResizeObserver(f).observe(h); else window.addEventListener('resize', f);
}
/* Page size for the same two pages: 70 to 150 %, the same saved number as the main page (site_zoom). The header keeps its size. CSS: --pz in tools/works/works.html. */
(function () {
  var R = document.documentElement, K = 'site_zoom', z = 100;
  function num(v) { return Math.max(70, Math.min(150, +v || 100)); }
  function paint() {
    if (z === 100) R.style.removeProperty('--pz'); else R.style.setProperty('--pz', z / 100);
    var b = document.getElementById('szBox'); if (!b) return;
    document.getElementById('szV').textContent = z + '%';
    b.querySelector('[data-z="-1"]').disabled = z <= 70; b.querySelector('[data-z="1"]').disabled = z >= 150;
  }
  function set(n) {   // what you were reading stays in its place
    var y = document.querySelector('header').offsetHeight + 12, e = scrollY > 20 && [].filter.call(document.elementsFromPoint(innerWidth / 2, y), function (x) { return !x.classList.contains('back'); })[0], t = e && e.closest('main') ? e.getBoundingClientRect().top : null;
    z = num(n); paint();
    if (t !== null) scrollBy(0, e.getBoundingClientRect().top - t);
    try { localStorage.setItem(K, z); } catch (x) {}
  }
  try { z = num(localStorage.getItem(K)); } catch (e) {}
  paint();
  document.addEventListener('DOMContentLoaded', function () {
    var a = document.getElementById('szBtn'), b = document.getElementById('szBox'); if (!a || !b) return;
    function open(o) { b.classList.toggle('on', o); a.setAttribute('aria-expanded', o); }
    paint();
    a.addEventListener('click', function () { open(!b.classList.contains('on')); });
    b.addEventListener('click', function (e) { var k = e.target.closest('button'); if (k) set(+k.dataset.z ? z + 10 * k.dataset.z : 100); });
    document.addEventListener('pointerdown', function (e) { if (!b.contains(e.target) && !a.contains(e.target)) open(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && b.classList.contains('on')) { open(false); a.focus(); } });
  });
  window.addEventListener('storage', function (e) { if (e.key === K) { z = num(e.newValue); paint(); } });
})();
