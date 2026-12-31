/* The start commands of the PC version, in one place: every <div class="pcc" data-os="linux|mac|pi"> on works.html and manual.html (30 Dec 2026) */
(function(){
  var U = 'https://github.com/ldijkman/Tasmota-android-test/releases/download/pc/scan-control.py';
  var cmd = function(os, lan){ return (os === 'mac' ? 'curl -L -o scan-control.py ' : 'wget -O scan-control.py ') + U + '\npython3 scan-control.py' + (lan ? ' --lan' : ''); };
  var NAME = {linux: 'Linux', mac: 'Mac', pi: 'Raspberry Pi'};
  var block = function(os, lan){
    return '<div class="pcb"><b>' + (lan ? '🏠 House server: with <span class="pcn">--lan</span>' : '💻 Begin on this computer only: without <span class="pcn">--lan</span>') + '</b><span>'
      + (lan ? 'For your phones and iPad too, and it runs your rules. It asks you to choose a PIN the first time.' : 'Other devices cannot open it, and rules do not run. You can turn that on later: 🏠 Turn on house server in the app window.') + '</span><pre tabindex="0">' + cmd(os, lan)
      + '</pre><button type="button" class="pcy" data-os="' + os + '" data-lan="' + (lan ? 1 : '') + '" aria-label="Copy the ' + NAME[os] + ' command ' + (lan ? 'with' : 'without') + ' --lan">📋 Copy ' + (lan ? 'with' : 'without') + ' --lan</button></div>'; };
  document.querySelectorAll('.pcc').forEach(function(e){ var os = e.dataset.os;
    e.innerHTML = block(os, true) + (os === 'pi' ? '' : block(os, false)) + '<p class="pch">Open a terminal, paste' + (os === 'mac' ? ' (Cmd + V)' : ' (Ctrl + Shift + V)') + ' and press Enter. <b>Update:</b> stop it with Ctrl + C and run the same lines again. Your setup stays.'
      + (os === 'mac' ? ' Does the Mac ask to install developer tools? Say yes: Python is in there.' : '') + '</p>'; });
  document.addEventListener('click', function(ev){ var b = ev.target.closest && ev.target.closest('.pcy'); if (!b) return;
    var t = cmd(b.dataset.os, !!b.dataset.lan), old = b.dataset.old || (b.dataset.old = b.textContent);
    var ok = function(){ b.textContent = '✓ Copied'; setTimeout(function(){ b.textContent = old; }, 1800); };
    var no = function(){ var r = document.createRange(); r.selectNodeContents(b.parentNode.querySelector('pre')); var s = getSelection(); s.removeAllRanges(); s.addRange(r); b.textContent = 'Selected: copy it yourself'; setTimeout(function(){ b.textContent = old; }, 3000); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(t).then(ok, no); else no(); });
})();
