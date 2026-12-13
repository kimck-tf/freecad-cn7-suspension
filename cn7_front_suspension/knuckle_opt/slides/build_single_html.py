# -*- coding: utf-8 -*-
"""발표 슬라이드를 HTML 파일 하나로 굽는다. 그림과 글꼴(쓰인 글자만 남긴 것)을 모두 base64 로 넣어 인터넷 없이 열린다.
python build_single_html.py <글꼴 폴더> [출력 파일=CN7_knuckle_lightweighting_slides.html]
글꼴 폴더에는 google/fonts 의 ofl/ibmplexsanskr/IBMPlexSansKR-{Regular,SemiBold,Bold}.ttf 와
ofl/jetbrainsmono/JetBrainsMono[wght].ttf(이름을 JetBrainsMono-wght.ttf 로) 를 둔다. TO 가상환경 python(fontTools)."""
import base64
import html
import io
import json
import os
import re
import sys

from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
DECK = os.path.join(HERE, 'deck', 'project')
FONTS = sys.argv[1]
OUT = os.path.join(HERE, sys.argv[2] if len(sys.argv) > 2 else 'CN7_knuckle_lightweighting_slides.html')


def read(p):
    return open(p, encoding='utf-8').read()


deck = json.load(open(os.path.join(DECK, 'deck.json'), encoding='utf-8'))
slides = '\n'.join(read(os.path.join(DECK, 'slides', sid + '.html')).strip() for sid in deck['order'])
css = read(os.path.join(DECK, 'deck.css'))

# 화면에 쓰는 안내 문구 (글꼴 subset 에 넣는다)
UI = ('다음 이전 처음 끝 전체 화면 발표자 노트 인쇄 도움말 닫기 키 조작 클릭 밀기 '
      '→ ← ↑ ↓ · / ? Space Enter Home End PageUp PageDown Esc F N P H')
# 그림: preview.py 의 LOCAL 대응표(/_blob/<id> → 로컬 파일)
LOCAL = dict(re.findall(r"^    '([0-9a-f]{32})': '([^']+)',$", read(os.path.join(HERE, 'preview.py')), re.M))
used = sorted(set(re.findall(r'/_blob/([0-9a-f]{32})', slides)))
missing = [k for k in used if k not in LOCAL]
assert not missing, missing
text = set(re.sub(r'/_blob/[0-9a-f]{32}', '', slides) + css + UI + deck['title'])
text |= {chr(c) for c in range(0x20, 0x7F)}
text = ''.join(sorted(text))
# 그림은 한 번씩만 넣는다(여러 장에 쓰인 그림이 있다): <img data-img="<id>"> 를 스크립트가 채운다.
# 무손실 WebP 가 작으면 그것을, 아니면 PNG 를 쓴다(화소는 그대로).
imgs = {}
for k in used:
    p = LOCAL[k] if ':' in LOCAL[k] else os.path.join(HERE, LOCAL[k])
    raw = open(p, 'rb').read()
    buf = io.BytesIO()
    Image.open(io.BytesIO(raw)).save(buf, 'WEBP', lossless=True, method=6)
    mime, data = ('image/webp', buf.getvalue()) if buf.tell() < len(raw) else ('image/png', raw)
    imgs[k] = 'data:%s;base64,%s' % (mime, base64.b64encode(data).decode())
    slides = slides.replace('src="/_blob/%s"' % k, 'data-img="%s"' % k)
assert '/_blob/' not in slides


def font_b64(name):
    opts = subset.Options()
    opts.layout_features = ['*']
    opts.name_IDs = ['*']
    opts.notdef_outline = True
    opts.hinting = False
    f = TTFont(os.path.join(FONTS, name))
    s = subset.Subsetter(opts)
    s.populate(text=text)
    s.subset(f)
    f.flavor = 'woff'
    buf = io.BytesIO()
    f.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


faces = []
for w, n in ((400, 'Regular'), (600, 'SemiBold'), (700, 'Bold')):
    faces.append("@font-face{font-family:'IBM Plex Sans KR';font-weight:%d;font-style:normal;font-display:block;"
                 "src:url(data:font/woff;base64,%s) format('woff')}" % (w, font_b64('IBMPlexSansKR-%s.ttf' % n)))
faces.append("@font-face{font-family:'JetBrains Mono';font-weight:100 800;font-style:normal;font-display:block;"
             "src:url(data:font/woff;base64,%s) format('woff')}" % font_b64('JetBrainsMono-wght.ttf'))

order = deck['order']
secs = sorted(deck['sections'].values(), key=lambda s: order.index(s['start']))
secs = [{'start': s['start'], 'name': s['description'].split(':')[0]} for s in secs]

TEMPLATE = r'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
__FONTFACE__
__DECK_CSS__
/* ---- 단일 파일 보기 ---- */
html, body { margin: 0; height: 100%; background: #0B131C; overflow: hidden; }
#stage { position: absolute; left: 50%; top: 50%; width: 1920px; height: 1080px; transform-origin: 50% 50%; }
#stage > section { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; overflow: hidden; display: none;
  -webkit-print-color-adjust: exact; print-color-adjust: exact; }
#stage > section.on { display: flex; animation: secin 240ms ease-out; }
@keyframes secin { from { opacity: 0; } to { opacity: 1; } }
#stage aside { display: none; }
#bar { position: fixed; left: 0; right: 0; bottom: 0; height: 4px; background: rgba(255,255,255,0.08); }
#bar i { display: block; height: 100%; width: 0; background: #E8692E; transition: width 200ms; }
#hud { position: fixed; right: 16px; bottom: 16px; font: 600 15px 'IBM Plex Sans KR', sans-serif; color: #DCE4EC;
  background: rgba(19,32,47,0.82); padding: 7px 14px; border-radius: 999px; opacity: 0; transition: opacity 300ms; pointer-events: none; }
body.ui #hud { opacity: 1; }
#notes { position: fixed; left: 0; right: 0; bottom: 0; max-height: 34vh; overflow: auto; box-sizing: border-box; display: none;
  padding: 18px 28px 26px; background: rgba(11,19,28,0.95); border-top: 3px solid #E8692E; color: #E6ECF2;
  font: 19px/1.65 'IBM Plex Sans KR', sans-serif; word-break: keep-all; }
#notes b { color: #F08A55; margin-right: 10px; }
body.notes #notes { display: block; }
#help { position: fixed; inset: 0; display: none; align-items: center; justify-content: center; background: rgba(11,19,28,0.7); }
body.help #help { display: flex; }
#help div { background: #F5F5F0; color: #13202F; border-radius: 14px; padding: 28px 36px; font: 17px/1.9 'IBM Plex Sans KR', sans-serif; }
#help h4 { margin: 0 0 8px 0; font-size: 20px; }
#help kbd { font: 700 14px 'JetBrains Mono', monospace; background: #13202F; color: #F5F5F0; border-radius: 5px; padding: 2px 7px; margin-right: 4px; }
@media (prefers-reduced-motion: reduce) { .rise, .fade, #stage > section.on { animation: none !important; } }
@media print {
  @page { size: 1920px 1080px; margin: 0; }
  html, body { height: auto; overflow: visible; background: none; }
  #stage { position: static; transform: none !important; width: 1920px; height: auto; }
  #stage > section { position: relative; display: flex !important; animation: none !important; }
  #stage > section + section { break-before: page; }
  .rise, .fade { animation: none !important; }
  #bar, #hud, #notes, #help { display: none !important; }
}
</style>
</head>
<body>
<div id="stage">
__SLIDES__
</div>
<div id="bar"><i></i></div>
<div id="hud"></div>
<div id="notes"></div>
<div id="help"><div>
<h4>조작</h4>
<kbd>→</kbd><kbd>Space</kbd><kbd>PageDown</kbd> 다음 · 화면 오른쪽 클릭<br>
<kbd>←</kbd><kbd>PageUp</kbd> 이전 · 화면 왼쪽 클릭 · 터치는 좌우로 밀기<br>
<kbd>Home</kbd><kbd>End</kbd> 처음 / 끝<br>
<kbd>F</kbd> 전체 화면 · <kbd>N</kbd> 발표자 노트 · <kbd>P</kbd> 인쇄(PDF로 저장)<br>
<kbd>H</kbd><kbd>?</kbd> 도움말 열기 / 닫기 · <kbd>Esc</kbd> 닫기
</div></div>
<script>
var IMGS = __IMAGES__;
Array.prototype.forEach.call(document.querySelectorAll('img[data-img]'), function (im) { im.src = IMGS[im.getAttribute('data-img')]; });
</script>
<script>
(function () {
  var S = Array.prototype.slice.call(document.querySelectorAll('#stage > section'));
  var N = S.length, cur = 0, timer = null;
  var SEC = __SECTIONS__;
  var stage = document.getElementById('stage'), bar = document.querySelector('#bar i');
  var hud = document.getElementById('hud'), notes = document.getElementById('notes'), body = document.body;
  function fit() {
    var s = Math.min(window.innerWidth / 1920, window.innerHeight / 1080);
    stage.style.transform = 'translate(-50%, -50%) scale(' + s + ')';
  }
  function secName(i) {
    var n = '';
    SEC.forEach(function (x) { for (var j = 0; j < N; j++) { if (S[j].id === x.start && j <= i) n = x.name; } });
    return n;
  }
  function flash() {
    body.classList.add('ui');
    clearTimeout(timer);
    timer = setTimeout(function () { body.classList.remove('ui'); }, 2200);
  }
  function show(i) {
    i = Math.max(0, Math.min(N - 1, i));
    S[cur].classList.remove('on');
    cur = i;
    S[cur].classList.add('on');
    bar.style.width = ((cur + 1) / N * 100) + '%';
    hud.textContent = (cur + 1) + ' / ' + N + ' · ' + secName(cur) + ' · H 도움말';
    var a = S[cur].querySelector('aside');
    notes.innerHTML = '';
    var b = document.createElement('b');
    b.textContent = (cur + 1) + ' / ' + N;
    notes.appendChild(b);
    notes.appendChild(document.createTextNode(a ? a.textContent.trim() : ''));
    if (location.hash !== '#' + (cur + 1)) history.replaceState(null, '', '#' + (cur + 1));
    flash();
  }
  function fromHash() {
    var h = decodeURIComponent(location.hash.slice(1));
    if (/^\d+$/.test(h)) return parseInt(h, 10) - 1;
    for (var j = 0; j < N; j++) { if (S[j].id === h) return j; }
    return 0;
  }
  function toggle(c) { body.classList.toggle(c); }
  document.addEventListener('keydown', function (e) {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    var k = e.key;
    if (body.classList.contains('help') && (k === 'Escape' || k === 'h' || k === 'H' || k === '?')) { toggle('help'); e.preventDefault(); return; }
    if (k === 'ArrowRight' || k === 'ArrowDown' || k === 'PageDown' || k === ' ' || k === 'Enter') show(cur + 1);
    else if (k === 'ArrowLeft' || k === 'ArrowUp' || k === 'PageUp' || k === 'Backspace') show(cur - 1);
    else if (k === 'Home') show(0);
    else if (k === 'End') show(N - 1);
    else if (k === 'f' || k === 'F') { if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen(); }
    else if (k === 'n' || k === 'N') toggle('notes');
    else if (k === 'p' || k === 'P') window.print();
    else if (k === 'h' || k === 'H' || k === '?') toggle('help');
    else if (k === 'Escape') body.classList.remove('notes');
    else return;
    e.preventDefault();
  });
  document.addEventListener('click', function (e) {
    if (body.classList.contains('help')) { toggle('help'); return; }
    if (e.target.closest('#notes')) return;
    if (e.clientX < window.innerWidth / 3) show(cur - 1); else show(cur + 1);
  });
  var tx = null;
  document.addEventListener('touchstart', function (e) { tx = e.touches[0].clientX; }, { passive: true });
  document.addEventListener('touchend', function (e) {
    if (tx === null) return;
    var dx = e.changedTouches[0].clientX - tx; tx = null;
    if (Math.abs(dx) > 50) show(dx < 0 ? cur + 1 : cur - 1);
  });
  document.addEventListener('mousemove', flash);
  window.addEventListener('resize', fit);
  window.addEventListener('hashchange', function () { var i = fromHash(); if (i !== cur) show(i); });
  fit();
  S[0].classList.add('on');
  show(fromHash());
})();
</script>
</body>
</html>
'''

out = TEMPLATE
for k, v in (('__TITLE__', html.escape(deck['title'])), ('__FONTFACE__', '\n'.join(faces)), ('__DECK_CSS__', css),
             ('__SECTIONS__', json.dumps(secs, ensure_ascii=False))):
    out = out.replace(k, v)
left = set(re.findall(r'__[A-Z0-9_]+__', out))
assert left == {'__SLIDES__', '__IMAGES__'}, left
out = out.replace('__SLIDES__', slides).replace('__IMAGES__', json.dumps(imgs))
open(OUT, 'w', encoding='utf-8', newline='\n').write(out)
print(os.path.basename(OUT), '%.2f MB' % (os.path.getsize(OUT) / 1e6), 'slides', len(order), 'images', len(used), 'glyph chars', len(text))
