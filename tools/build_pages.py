# -*- coding: utf-8 -*-
"""_stage/index.html(단일 SPA) → 기존과 동일한 다중 URL 페이지로 분해"""
import io, re, json, os

old = io.open('/tmp/old_app.js', encoding='utf-8').read()
PATH  = json.loads(re.search(r'var NAGMA_PATH=(\{.*?\});', old, re.S).group(1))
SECOF = json.loads(re.search(r'var NAGMA_SECOF=(\{.*?\});', old, re.S).group(1).replace(',}','}'))
SECOF.update({'news-press':'news','news-cert':'news','news-event':'news','news-video':'news'})
meta  = json.load(io.open('/tmp/page_meta.json', encoding='utf-8'))
SITE  = 'https://nagma.co.kr'

s = io.open('_stage/index.html', encoding='utf-8').read()
head  = s[:s.index('</head>')]
pre   = s[s.index('<body>') + len('<body>'): s.index('<main id="app">')]
post  = s[s.index('</main>') + len('</main>'): s.index('</body>')].replace('<script src="/assets/js/app.js" defer></script>', '')

blocks = {}
ms = list(re.finditer(r'<div class="page" data-page="([^"]+)"', s))
for i, m in enumerate(ms):
    end = ms[i+1].start() if i+1 < len(ms) else s.index('</main>')
    blocks[m.group(1)] = s[m.start():end]

def to_url(key, cur):
    """해시 키 → 실제 경로 (기존 hrefFor와 같은 규칙)"""
    if key in PATH:  return PATH[key]
    if key in SECOF: return '#' + key if SECOF[key] == cur else PATH[SECOF[key]] + '#' + key
    return '#' + key

KEEP = {'', 'nagma-logo'}
def fix_links(html, cur):
    def r(m):
        k = m.group(1)
        if k in KEEP: return m.group(0)
        return 'href="%s"' % to_url(k, cur)
    return re.sub(r'href="#([a-z0-9-]*)"', r, html)

def breadcrumb(pg, title, url):
    items = [{"@type":"ListItem","position":1,"name":"홈","item":SITE + "/"}]
    if pg != 'home':
        items.append({"@type":"ListItem","position":2,"name":title.split(' | ')[0],"item":url})
    return json.dumps({"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":items}, ensure_ascii=False)

written = []
for pg, blk in blocks.items():
    mt = meta.get(pg)
    if not mt:
        print('메타 없음, 건너뜀:', pg); continue
    url = SITE + PATH[pg]
    h = head
    h = re.sub(r'<title>[^<]*</title>', '<title>%s</title>' % mt['title'], h)
    h = re.sub(r'<meta name="description" content="[^"]*">',
               '<meta name="description" content="%s">' % mt['desc'], h)
    h = re.sub(r'<meta property="og:title" content="[^"]*">',
               '<meta property="og:title" content="%s">' % mt['title'], h)
    h = re.sub(r'<meta property="og:description" content="[^"]*">',
               '<meta property="og:description" content="%s">' % mt['desc'], h)
    extra = ('<link rel="canonical" href="%s">\n'
             '<meta property="og:url" content="%s">\n'
             '<meta property="og:type" content="website">\n'
             '<meta property="og:site_name" content="NAGMA">\n'
             '<meta property="og:image" content="%s/assets/img/og-image.jpg">\n'
             '<meta property="og:locale" content="ko_KR">\n'
             '<meta name="twitter:card" content="summary_large_image">\n'
             '<meta name="theme-color" content="#ffffff">\n'
             '<link rel="icon" href="%s/assets/img/favicon.png">\n'
             '<link rel="apple-touch-icon" href="%s/assets/img/apple-touch-icon.png">\n'
             '<script type="application/ld+json">%s</script>\n'
             ) % (url, url, SITE, SITE, SITE, breadcrumb(pg, mt['title'], url))
    body_tag = '<body data-page="%s"%s>' % (pg, ' data-title-en="%s"' % mt['titleen'] if mt['titleen'] else '')
    doc = (h + extra + '</head>\n' + body_tag
           + fix_links(pre, pg)
           + '<main id="app">\n' + fix_links(blk.replace('" hidden>', '">', 1), pg) + '</main>'
           + fix_links(post, pg)
           + '\n<script src="/assets/js/app.js" defer></script>\n</body>\n</html>\n')
    out = mt['file']
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    io.open(out, 'w', encoding='utf-8').write(doc)
    written.append((out, len(doc)))

for f, n in written: print('%-30s %6d' % (f, n))
print(len(written), '개 생성')
