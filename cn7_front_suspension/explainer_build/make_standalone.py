# 게시용 HTML 조각 -> 이미지를 base64로 내장한 독립 실행 HTML 파일
import base64, os, re, sys

src, shots, out = sys.argv[1], sys.argv[2], sys.argv[3]
IMG = {
    'img/overview_straight.png': 'overview_straight.png',
    'img/v1_overview_straight.png': 'v1/overview_straight.png',
    'img/top_three_poses.png': 'top_three_poses.png',
    'img/corner_rh_detail.png': 'corner_rh_detail.png',
    'img/rack_pinion_mesh.png': 'rack_pinion_mesh.png',
    'img/steering_sweep.gif': 'steering_sweep.gif',
}
MIME = {'.png': 'image/png', '.gif': 'image/gif'}

body = open(src, encoding='utf-8').read()
for ref, rel in IMG.items():
    path = os.path.join(shots, rel)
    data = base64.b64encode(open(path, 'rb').read()).decode('ascii')
    uri = 'data:%s;base64,%s' % (MIME[os.path.splitext(rel)[1]], data)
    n = body.count('src="%s"' % ref)
    assert n >= 1, ref
    body = body.replace('src="%s"' % ref, 'src="%s"' % uri)
assert 'src="img/' not in body

# 게시 시 붙던 문서 골격과 기본 리셋을 직접 넣는다
head_end = body.index('</style>') + len('</style>')
head, rest = body[:head_end], body[head_end:]
reset = ('<style>html{color-scheme:light}body{margin:0}img{max-width:100%}'
         '[hidden]{display:none!important}</style>\n')
html = ('<!doctype html>\n<html lang="ko">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        + reset + head + '\n</head>\n<body>\n' + rest.strip() + '\n</body>\n</html>\n')
open(out, 'w', encoding='utf-8', newline='\n').write(html)
print(out, '%.2f MB' % (os.path.getsize(out) / 1e6))
