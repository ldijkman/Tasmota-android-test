/* "Help us improve this page": the same box at the bottom of every page (26 Dec 2026, idea: Home Assistant).
   Give feedback = a new GitHub discussion (category General) with the page already filled in.
   Yes / No = only counted, with GoatCounter (no cookies, no personal data). */
{
const GH = 'https://github.com/ldijkman/Tasmota-android-test/discussions', B = '/Tasmota-android-test/';
/* title, question, yes, no, thanks, sorry, text, give, see, no account?, share, group, copied, made with AI (his words, 1 Jan 2027) */
const T = {
 en:['Help us improve this page','Was this page helpful?','Yes','No','Thank you!','Sorry! Tell us what is missing.','Something wrong, unclear or missing? The page is already filled in for you.','Give feedback','See feedback','No GitHub account?','Share via Telegram','with our group','Text copied. Paste it in the group.','Ai-generated pages. I have not read or checked them all.'],
 nl:['Help ons deze pagina beter te maken','Had je iets aan deze pagina?','Ja','Nee','Dank je wel!','Sorry! Vertel ons wat er mist.','Iets fout, onduidelijk of vergeten? De pagina is al voor je ingevuld.','Geef feedback','Bekijk feedback','Geen GitHub-account?','Deel via Telegram','met onze groep','Tekst gekopieerd. Plak hem in de groep.','Pagina’s gemaakt met Ai. Ik heb ze niet allemaal gelezen of gecontroleerd.'],
 de:['Hilf uns, diese Seite zu verbessern','War diese Seite hilfreich?','Ja','Nein','Danke!','Schade! Sag uns, was fehlt.','Etwas falsch, unklar oder vergessen? Die Seite ist schon für dich eingetragen.','Feedback geben','Feedback ansehen','Kein GitHub-Konto?','Über Telegram teilen','mit unserer Gruppe','Text kopiert. Füge ihn in der Gruppe ein.','Ai-generierte Seiten. Ich habe nicht alle gelesen oder geprüft.'],
 fr:['Aidez-nous à améliorer cette page','Cette page vous a-t-elle été utile\u00a0?','Oui','Non','Merci\u00a0!','Désolé\u00a0! Dites-nous ce qui manque.','Une erreur, un oubli, pas clair\u00a0? La page est déjà indiquée pour vous.','Donner un avis','Voir les avis','Pas de compte GitHub\u00a0?','Partager via Telegram','avec notre groupe','Texte copié. Collez-le dans le groupe.','Pages générées par Ai. Je ne les ai pas toutes lues ni vérifiées.'],
 pl:['Pomóż nam ulepszyć tę stronę','Czy ta strona była pomocna?','Tak','Nie','Dziękujemy!','Przykro nam! Napisz, czego brakuje.','Coś jest błędne, niejasne albo brakuje? Strona jest już wpisana.','Napisz opinię','Zobacz opinie','Nie masz konta GitHub?','Udostępnij przez Telegram','z naszą grupą','Tekst skopiowany. Wklej go w grupie.','Strony wygenerowane przez Ai. Nie wszystkie przeczytałem i sprawdziłem.'],
 es:['Ayúdanos a mejorar esta página','¿Te ha sido útil esta página?','Sí','No','¡Gracias!','¡Lo sentimos! Dinos qué falta.','¿Algo mal, poco claro o que falta? La página ya está indicada.','Dar tu opinión','Ver opiniones','¿Sin cuenta de GitHub?','Compartir por Telegram','con nuestro grupo','Texto copiado. Pégalo en el grupo.','Páginas generadas con Ai. No las he leído ni revisado todas.'],
 uk:['Допоможіть нам покращити цю сторінку','Чи була ця сторінка корисною?','Так','Ні','Дякуємо!','Шкода! Напишіть, чого бракує.','Щось неправильно, незрозуміло чи бракує? Сторінку вже вказано.','Залишити відгук','Переглянути відгуки','Немає акаунта GitHub?','Поділитися через Telegram','з нашою групою','Текст скопійовано. Вставте його в групі.','Сторінки створені ШІ. Я не всі прочитав і перевірив.'],
 ru:['Помогите нам улучшить эту страницу','Была ли эта страница полезной?','Да','Нет','Спасибо!','Жаль! Напишите, чего не хватает.','Что-то неверно, непонятно или не хватает? Страница уже указана.','Оставить отзыв','Посмотреть отзывы','Нет аккаунта GitHub?','Поделиться через Telegram','с нашей группой','Текст скопирован. Вставьте его в группе.','Страницы созданы ИИ. Я не все прочитал и проверил.'],
 bg:['Помогнете ни да подобрим тази страница','Беше ли полезна тази страница?','Да','Не','Благодарим!','Съжаляваме! Кажете ни какво липсва.','Нещо грешно, неясно или липсващо? Страницата вече е попълнена.','Дайте мнение','Вижте мненията','Нямате акаунт в GitHub?','Сподели през Telegram','с нашата група','Текстът е копиран. Поставете го в групата.','Страници, създадени с ИИ. Не съм прочел и проверил всички.'],
 sv:['Hjälp oss att förbättra den här sidan','Var sidan till hjälp?','Ja','Nej','Tack!','Tråkigt! Berätta vad som saknas.','Något som är fel, oklart eller saknas? Sidan är redan ifylld.','Ge feedback','Se feedback','Inget GitHub-konto?','Dela via Telegram','med vår grupp','Texten är kopierad. Klistra in den i gruppen.','Ai-genererade sidor. Jag har inte läst eller kontrollerat alla.']};
const NAME = {'':'Main page','nerd.html':'Nerd page','works.html':'What works','manual.html':'How it works','projects.html':'Build it yourself','videos.html':'Videos','cam-flash.html':'ESP32 camera installer','chart-setup.html':'Chart setup on a PC','safety.html':'App safety','nl-alert.html':'Turn off NL-Alert','factory-reset.html':'Factory reset an old phone'};
const lang = (document.documentElement.lang || 'en').slice(0, 2), t = T[lang] || T.en;
const file = () => location.pathname.replace(B, '').replace(/^\//, '').replace(/^[a-z]{2}\/(?=$|index)/, '').replace(/index\.html$/, '');
/* -> [name, address, true = page of one brand] */
function page(){
  const f = file(), h = location.hash; let n = NAME[f] || f, one = false;
  if (f === 'works.html' && h && h !== '#brands'){
    const x = document.querySelector('#p-one:not([hidden]) h1');
    if (h === '#versions') n = 'App versions'; else if (x){ n = x.textContent; one = true; }
  }
  if ((f === 'nerd.html' || f === 'manual.html' || f === 'projects.html') && /^#[\w-]{1,60}$/.test(h) && !/^#(video-|fb)/.test(h) && document.getElementById(h.slice(1))) n += ', ' + h.slice(1).replace(/-/g, ' ');
  if (!f && lang !== 'en') n += ' (' + lang + ')';
  return [n, location.origin + location.pathname + (/^#[\w-]{1,60}$/.test(h) ? h : ''), one];
}
const box = document.createElement('section'); box.id = 'fbBox'; box.setAttribute('aria-labelledby', 'fbT');
box.innerHTML = `<style>
#fbBox{box-sizing:border-box;width:auto;max-width:760px;margin:44px auto 36px;padding:0 16px;font-size:16px;line-height:1.5;text-align:left;color:#e8e4da}
#fbBox *{box-sizing:border-box}
#fbBox .fb{border:1px solid #2b3b5f;border-radius:16px;background:#141e33;padding:18px 20px}
#fbBox h2{font:700 19px/1.25 inherit;font-size:19px;margin:0 0 8px;color:#fff;letter-spacing:0;text-align:left}
#fbBox p{margin:0;font-size:16px;color:#c3cad8;max-width:none}
#fbBox p.ai{margin:0 0 12px;font-weight:700;color:#ffd48a}:root[data-theme=light] #fbBox p.ai{color:#8a5200}
#fbBox .r{display:flex;flex-wrap:wrap;gap:8px 10px;align-items:center;margin:0 0 12px;min-height:44px}
#fbBox button,#fbBox a.b{font:inherit;font-weight:700;display:inline-flex;align-items:center;gap:7px;min-height:44px;padding:6px 16px;border:0;border-radius:22px;background:#23365c;color:#fff;text-decoration:none;cursor:pointer}
#fbBox a.b.m{background:#f0a630;color:#1b1304}
#fbBox button:hover,#fbBox a.b:hover{filter:brightness(1.15)}
#fbBox :focus-visible{outline:3px solid #f0a630;outline-offset:2px}
#fbBox #fbQ span{margin-right:4px}
@media (max-width:480px){#fbBox #fbQ span,#fbBox .r.e small{flex:0 0 100%}}
#fbBox .r.e{margin:14px 0 0}
#fbBox #fbCp:not(:empty){margin:12px 0 0;font-weight:700;color:#3ddc84}
#fbBox small{font-size:14.5px;color:#a9b2c5}#fbBox small a{color:#ffd48a}
</style><div class="fb"><p class="ai">🤖 ${t[13]}</p><h2 id="fbT">${t[0]}</h2><div class="r" id="fbQ" aria-live="polite"></div><p>${t[6]}</p>
<div class="r e"><a class="b m" id="fbGo" target="_blank" rel="noopener">💬 ${t[7]}</a><a class="b" id="fbSee" target="_blank" rel="noopener">👀 ${t[8]}</a><small>${t[9]} <a id="fbTg" target="_blank" rel="noopener">${t[10]}</a> ${t[11]}: <a id="fbGr" href="https://t.me/Tasmota_Shelly" target="_blank" rel="noopener">Tasmota &amp; Shelly</a></small></div><p id="fbCp" role="status"></p></div>`;
const foot = document.querySelector('body > footer'), main = document.querySelector('main');
if (foot) foot.before(box); else (main || document.body).append(box);
const el = i => box.querySelector('#' + i);

function count(v, n){
  const go = () => window.goatcounter && window.goatcounter.count && window.goatcounter.count({path: 'helpful-' + v + ': ' + n, title: 'Was this page helpful? ' + v, event: true});
  if (window.goatcounter && window.goatcounter.count) return go();
  if (document.querySelector('script[data-goatcounter]')) return;
  window.goatcounter = {no_onload: true}; /* a page without the counter: only this one tap is counted */
  const s = document.createElement('script'); s.dataset.goatcounter = 'https://tasmota-scan-control.goatcounter.com/count'; s.src = 'https://gc.zgo.at/count.js'; s.onload = go; document.head.append(s);
}
/* Telegram drops the text of a link to a group (its apps only fill in text for one person), and the share link
   can't choose the group: so our group's link copies the text first, then opens the group */
let tg = '';
async function copy(x){
  try { await navigator.clipboard.writeText(x); return true; } catch(e){}
  const a = document.createElement('textarea'); a.value = x; a.style.cssText = 'position:fixed;top:0;opacity:0'; box.append(a); a.select();
  let ok = false; try { ok = document.execCommand('copy'); } catch(e){} a.remove(); return ok;
}
el('fbGr').addEventListener('click', async e => {
  if (e.ctrlKey || e.metaKey || e.shiftKey) return;
  e.preventDefault(); const g = el('fbGr').href;
  if (await copy(tg)){ el('fbCp').textContent = '📋 ' + t[12]; await new Promise(f => setTimeout(f, 900)); }
  const w = open(g, '_blank'); if (w) w.opener = null; else location.href = g;
});
const done = {};
function fill(){
  const [n, u, one] = page();
  const body = '**Page:** ' + u + '\n\n' + (one ? '**My device (exact model):** \n**App version:** \n**Works / does not work:** \n\n' : '') + '**My feedback:** \n\n';
  el('fbGo').href = GH + '/new?' + new URLSearchParams({category: 'general', title: 'Feedback: ' + n, body});
  tg = 'Feedback: ' + n + '\n' + u + '\n\n' + (one ? 'My device (exact model): \nApp version: \nWorks / does not work: \n\n' : '') + 'My feedback: ';
  el('fbTg').href = 'https://t.me/share/url?url=' + encodeURIComponent(u) + '&text=' + encodeURIComponent(tg.replace(u + '\n', ''));
  el('fbSee').href = GH + '?' + new URLSearchParams({discussions_q: 'in:title "Feedback: ' + n + '"'});
  const q = el('fbQ'), qs = document.createElement('span'); qs.textContent = done[n] || t[1]; q.replaceChildren(qs);
  if (!done[n]) for (const [v, e, w] of [['yes', '👍', t[2]], ['no', '👎', t[3]]]){
    const b = document.createElement('button'); b.type = 'button'; b.textContent = e + ' ' + w;
    b.onclick = () => { count(v, n); done[n] = v === 'yes' ? '💚 ' + t[4] : t[5]; fill(); if (v === 'no') el('fbGo').focus({preventScroll: true}); };
    q.append(b);
  }
}
fill(); addEventListener('hashchange', () => { el('fbCp').textContent = ''; setTimeout(fill); });
}
