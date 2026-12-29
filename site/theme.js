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
