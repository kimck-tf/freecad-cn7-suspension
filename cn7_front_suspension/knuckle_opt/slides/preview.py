# -*- coding: utf-8 -*-
"""슬라이드 로컬 미리보기: python preview.py id [id ...] → preview/<id>.png (헤드리스 Chrome, 1920x1080)
/_blob/<id> 는 asset_map.txt 와 로컬 파일 목록으로 바꾼다. 넘치는 요소는 콘솔에 적는다."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DECK = os.path.join(HERE, 'deck', 'project')
CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
LOCAL = {
    '410e0c5c16149d3656f85ab599e48e9d': 'deck_img/fc_window_assembly.png',
    '8948296e3f5724efd7de97025ff6f930': 'deck_img/fc_window_cast8.png',
    '205322a9f1cb13faaab2c1742adc7bcc': 'deck_img/assembly_iso.png',
    'a85aafc94c363a252e6241bea88f5643': 'deck_img/ppm_femodel.png',
    '77d0e7dabb7e0a5e81c68f7c7401b56d': 'C:/_PYTHON/0_CK_Project/20. FreeCad_MCP/cn7_front_suspension/knuckle_opt/geom/pipe/sections_c8_g.png',
    '888d62a28e1a205ab1eab01502f82d18': 'cap/shape_base_fo.png',
    '7443701b31e0cc9a9272a1be000e9375': 'cap/shape_h25w2_vf19_fo.png',
    '22516771718a95cf7c7346bf1495a035': 'cap/shape_c8_g_fo.png',
    'e3010873e9e384a1827a7bf8689c617a': 'cap/shape_c12_e_fo.png',
    '18c8ffb644648e63cdabe9edd882d13e': 'cap/shape_h25w2_vf19_ri.png',
    '921050be50305233141542a00c285239': 'cap/shape_c8_g_ri.png',
    'e5b774db488e0959c710fa6a7e15d2f6': 'deck_img/chart_candidates.png',
    '586079333437a486da773ff04c799b09': 'deck_img/design_space_Y.png',
    '490c3de9478a92c7d59cfbd756cd7e49': 'deck_img/simp_thick_change.png',
    '06f9a41348bfb1af11716e2ecb69bd9d': 'deck_img/chart_ratios.png',
    '21e3e610072d7ea69679d3fefdcc3b0e': 'deck_img/chart_timeline.png',
    'c0a4045cffea4aa15837fe806982515c': 'deck_img/ppm_window_results_v2.png',
    '8b60b2a30e6a2b39b00b77494bb3caba': 'deck_img/stress_tre_y_simp_v2.png',
    '06137f0a0d954b2b8df7fb2ca8928981': 'deck_img/cast_view_c8_g_2p.png',
    # 12-14 추가(조합 하중·3차 결과). 아티팩트에 아직 올리지 않은 로컬 키: md5('local:<경로>')
    'd7ec1931841606f28321670038a10e39': 'cap/shape_c8_g_sdf5_fe_fo.png',
    'c12e355fce519b78c62bd70d0e669f62': 'cap/shape_c8_g_sdf5_fe_ri.png',
    'ca008e96aa13fa0f2f1f0581b5b6a463': 'deck_img/chart_smooth.png',
    'fcedbcaf7b045d2269b7450aed64eb99': 'deck_img/chart_combo.png',
    'ea9c3c6202771d60119a190332405298': 'deck_img/smooth_knuckle_base_fine_out.png',
    '4f92ed9ab2ee54dfa9278da33a049f0b': 'deck_img/smooth_knuckle_base_fine_in.png',
    '3ad38d95d842c892eb5e88f3aca6f8ff': 'deck_img/smooth_c8_g_tess_out.png',
    '3eb0e1ca2f4f51e42f72a9129f3f4d33': 'deck_img/smooth_c8_g_tess_in.png',
    'c0d1ddeeee59b77b5095158ecee78bb9': 'deck_img/smooth_c8_g_sdf5_out.png',
    '6a01310dbb8c341d6b343d868521070b': 'deck_img/smooth_c8_g_sdf5_in.png',
    'aa603c05e88e4031f943a2c11af78a62': 'deck_img/smooth_c8_g_sc5_out.png',
}
HEAD = '''<!DOCTYPE html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+KR:wght@400;600;700&display=swap">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&display=swap">
<link rel="stylesheet" href="%s">
<style>html,body{margin:0;background:#888} section{width:1920px;height:1080px;overflow:hidden;position:relative} aside{display:none}
.rise,.fade{animation:none!important}</style></head><body>'''
TAIL = '''<script>
document.fonts.ready.then(()=>{const s=document.querySelector('section');const r=s.getBoundingClientRect();const bad=[];
s.querySelectorAll('*').forEach(e=>{if(e.closest('aside'))return;const b=e.getBoundingClientRect();if(b.width==0)return;
if(b.right>r.right-127.5||b.bottom>r.bottom-127.5||b.left<r.left+127.5||b.top<r.top+127.5){bad.push(e.tagName+'.'+e.className+' '+Math.round(b.left)+','+Math.round(b.top)+','+Math.round(b.right)+','+Math.round(b.bottom))}
if(e.scrollWidth>e.clientWidth+2&&getComputedStyle(e).overflow!='visible'){bad.push('SCROLL '+e.tagName)}});
const t=document.createElement('pre');t.id='ovf';t.textContent=bad.slice(0,12).join('\\n');t.style.display='none';document.body.appendChild(t);document.title='done';});
</script></body></html>'''
os.makedirs(os.path.join(HERE, 'preview'), exist_ok=True)
for sid in sys.argv[1:]:
    html = open(os.path.join(DECK, 'slides', sid + '.html'), encoding='utf-8').read()
    for k, v in LOCAL.items():
        p = v if ':' in v else os.path.join(HERE, v).replace(os.sep, '/')
        html = html.replace('/_blob/' + k, 'file:///' + p)
    page = os.path.join(HERE, 'preview', sid + '.html')
    css = 'file:///' + os.path.join(DECK, 'deck.css').replace(os.sep, '/')
    open(page, 'w', encoding='utf-8').write(HEAD % css + html + TAIL)
    png = os.path.join(HERE, 'preview', sid + '.png')
    subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files',
                    '--window-size=1920,1080', '--virtual-time-budget=6000', '--screenshot=' + png, 'file:///' + page.replace(os.sep, '/')],
                   capture_output=True, timeout=120)
    dom = subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--allow-file-access-from-files', '--window-size=1920,1080',
                          '--virtual-time-budget=6000', '--dump-dom', 'file:///' + page.replace(os.sep, '/')],
                         capture_output=True, timeout=120).stdout.decode('utf-8', 'replace')
    i = dom.find('<pre id="ovf"')
    ovf = dom[dom.find('>', i) + 1:dom.find('</pre>', i)] if i >= 0 else '(검사 실패)'
    print(sid, 'OK' if not ovf.strip() else 'OUTSIDE PADDING:\n  ' + ovf.replace('\n', '\n  '))
