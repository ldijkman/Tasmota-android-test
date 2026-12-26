#!/usr/bin/env python3
"""Build site/safety.html from safety.md (run after every edit of safety.md).

GitHub strips target="_blank" from links in .md files, so the website has its own
copy where every outside link opens in a new tab.
"""
import re, pathlib, markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
REPO = 'https://github.com/ldijkman/Tasmota-android-test/blob/main/'
TREE = 'https://github.com/ldijkman/Tasmota-android-test/tree/main/'

md = (ROOT / 'safety.md').read_text(encoding='utf-8')
md = re.sub(r'(?<![(<"`])(https?://[^\s)<>`|]+?)([.,;:]?(?:\s|$))', r'<\1>\2', md)   # bare URLs -> links
body = markdown.markdown(md, extensions=['tables', 'fenced_code'])

def fix(m):
    href = m.group(1)
    if not re.match(r'^(https?:|mailto:|#)', href):          # repo-relative link -> GitHub
        href = (TREE if href.endswith('/') else REPO) + href
    if href.startswith('#'):
        return f'<a href="{href}">'
    return f'<a href="{href}" target="_blank" rel="noopener">'

body = re.sub(r'<a href="([^"]*)">', fix, body)
body = re.sub(r'<table>', '<div class="tw"><table>', body).replace('</table>', '</table></div>')

page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>App safety · Shelly &amp; Tasmota Scan &amp; Control</title>
<meta name="description" content="No malware, no trackers, no cloud. The security review, the MobSF scan and what each warning means.">
<meta property="og:title" content="App safety: Shelly &amp; Tasmota Scan &amp; Control">
<meta property="og:description" content="No malware, no trackers, no cloud. The security review, the MobSF scan and what each warning means.">
<meta property="og:url" content="https://ldijkman.github.io/Tasmota-android-test/safety.html">
<link rel="canonical" href="https://ldijkman.github.io/Tasmota-android-test/safety.html">
<style>
  :root{{--bg:#0e1525;--card:#151f36;--line:#2a3757;--ink:#ecebe6;--muted:#a3abbd;--amber:#f0a630;--green:#3ddc84}}
  *{{box-sizing:border-box}}
  body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}}
  main{{max-width:900px;margin:0 auto;padding:22px 18px 60px}}
  a{{color:var(--amber)}}
  .back{{display:inline-block;margin-bottom:10px;font-weight:700;text-decoration:none}}
  h1{{font-size:1.9rem;line-height:1.2;margin:6px 0 12px}}
  h2{{font-size:1.3rem;margin:34px 0 10px;color:var(--amber)}}
  .tw{{overflow-x:auto;margin:12px 0}}
  table{{border-collapse:collapse;width:100%;font-size:.93rem;background:var(--card);border-radius:12px;overflow:hidden}}
  th,td{{border:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}}
  th{{background:#1c2740}}
  code{{background:#0b1120;border:1px solid var(--line);border-radius:6px;padding:1px 5px;font-size:.88em;word-break:break-all}}
  pre code{{display:block;padding:10px;overflow-x:auto}}
  li{{margin:4px 0}}
  blockquote{{margin:18px 0;padding:12px 16px;background:var(--card);border-left:4px solid var(--amber);border-radius:10px}}
  blockquote p{{margin:6px 0}}
  .src{{color:var(--muted);font-size:.85rem;margin-top:30px}}
</style>
<script data-goatcounter="https://tasmota-scan-control.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
</head>
<body>
<main>
<a class="back" href="./">← Website</a>
{body}
<p class="src"><a href="./">← Back to the website</a> · Also on GitHub: <a href="{REPO}safety.md" target="_blank" rel="noopener">safety.md</a></p>
</main>
<script src="/Tasmota-android-test/feedback.js" defer></script>
</body>
</html>
'''
(ROOT / 'site' / 'safety.html').write_text(page, encoding='utf-8')
print('site/safety.html written')
