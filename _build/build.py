#!/usr/bin/env python3
"""Static site generator for the Oil + Water site (editorial edition).
   python3 _build/build.py   (reads data.json, writes every page into the project root)"""
import json, os, re, html, datetime
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
D = json.load(open(os.path.join(os.path.dirname(__file__), 'data.json')))
LIVE = 'https://oilandwaterbk.com'
E = html.escape
PRODUCTS = {p['slug']: p for p in D['products']}
BY_RAW = {p['raw'].lower(): p for p in D['products'] if not p['sub']}

# ------------------------------------------------------------------ helpers
def pref(depth): return '../' * depth
def money(v): return ('$%.2f' % v).replace('.00', '')
def autolink(t):
    t = E(t)
    t = re.sub(r'([\w.+-]+@[\w-]+\.[\w.]+\w)', r'<a href="mailto:\1">\1</a>', t)
    t = re.sub(r'(https?://[^\s<)]+)', r'<a href="\1" target="_blank" rel="noopener">\1</a>', t)
    return t
def fdate(ms=None, iso=None):
    return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc) if ms else datetime.datetime.strptime(iso, '%Y-%m-%d')
def nice(d, long=False): return '%s %d, %d' % (d.strftime('%B' if long else '%b'), d.day, d.year)
def clip(s, n):
    """Shorten to n characters on a word boundary, never mid-word."""
    if len(s) <= n: return s
    cut = s[:n].rsplit(' ', 1)[0].rstrip(' ,;:-(')
    return cut + '…'
def whole(s):
    """Scraped excerpts are sometimes cut mid-word; end them on a whole word."""
    s = s.strip()
    return s if not s or s[-1] in '.!?…”"' else s.rsplit(' ', 1)[0].rstrip(' ,;:-(') + '…'
def tc(s): return s.title().replace("’S", "’s").replace("'S", "'s")
PROPER = ['Oil + Water', 'Brazil', 'NYC', 'Brooklyn', 'New York', 'One Tree Planted', 'USDA', 'USA', 'Dead Sea', 'French', 'Roman', 'Bulgarian', 'Moroccan', 'Amazon', 'Erika Martins', 'Fuller’s']
def sc(s):
    """Sentence case for the shouty headings that come out of the CMS; mixed-case text is left alone."""
    s = s.strip().strip('"“”… ').rstrip('.') if s.upper() == s else s.strip()
    if s.upper() != s: return s
    out = s[:1].upper() + s[1:].lower()
    for p in PROPER: out = re.sub(r'\b' + re.escape(p) + r'\b', p, out, flags=re.I)
    out = re.sub(r'\bi\b', 'I', out)                                             # the pronoun
    out = re.sub(r'(\| )([a-z])', lambda m: m.group(1) + m.group(2).upper(), out)  # "Title | Publication"
    return out
_meta = {}
def meta(src):
    """(width, height, is_cutout). Cut-outs are packshots on pure white; they get blended onto the tinted plates."""
    if src not in _meta:
        try:
            from PIL import Image
            im = Image.open(os.path.join(ROOT, src)).convert('RGB'); w, h = im.size
            pts = [(3, 3), (w - 4, 3), (3, h - 4), (w - 4, h - 4), (w // 2, 3)]
            _meta[src] = (w, h, all(min(im.getpixel(p)) >= 248 for p in pts))
        except Exception: _meta[src] = (0, 0, False)
    return _meta[src]
def img(src, alt='', cls='', lazy=True, extra=''):
    w, h, cut = meta(src)
    c = (cls + ' cut').strip() if cut else cls
    return '<img src="{R}%s" alt="%s"%s%s%s%s>' % (src, E(alt), ' width="%d" height="%d"' % (w, h) if w else '', ' class="%s"' % c if c else '', ' loading="lazy"' if lazy else '', extra)
def plus_list(items): return '<ul class="plus">%s</ul>' % ''.join('<li>%s</li>' % x for x in items)
def short_line(v): v = v.strip(); return 2 < len(v) <= 130 and v[-1] not in '.!?:”"' and v.strip('_ ') != ''
def blocks_html(bl):
    out, i = [], 0
    while i < len(bl):
        t, v = bl[i]
        if t == 'li':
            items = []
            while i < len(bl) and bl[i][0] == 'li': items.append(autolink(bl[i][1])); i += 1
            out.append(plus_list(items)); continue
        if t == 'p' and short_line(v):
            j = i
            while j < len(bl) and bl[j][0] == 'p' and short_line(bl[j][1]): j += 1
            if j - i >= 3:  # the CMS stores simple lists as runs of one-line paragraphs
                out.append(plus_list(autolink(x[1]) for x in bl[i:j])); i = j; continue
        if t == 'img': out.append('<figure>%s</figure>' % img(v))
        elif t in ('h1', 'h2', 'h3', 'h4', 'h5') and len(v) > 110: out.append('<blockquote class="pull">%s</blockquote>' % autolink(v))  # a heading this long is a pull quote
        elif t in ('h1', 'h2', 'h3', 'h4', 'h5'): out.append('<%s>%s</%s>' % (t, autolink(sc(v)), t))
        elif t == 'blockquote': out.append('<blockquote>%s</blockquote>' % autolink(v))
        elif v.strip('_ ') == '': out.append('<hr>')
        else: out.append('<p>%s</p>' % autolink(v))
        i += 1
    return '\n'.join(out)
MAT = re.compile(r'^([^-–]{3,80}) [-–] (.*(?:recycl|reus|compost|renewable|biodegrad).*)$', re.I)
def rich(bl):
    """Mission-page rendering: runs of short lines become ruled lists, 'material - attributes' lines become a table."""
    out, i = [], 0
    while i < len(bl):
        t, v = bl[i]
        if t == 'p':
            j = i
            while j < len(bl) and bl[j][0] == 'p': j += 1
            runs = []
            for line in [x[1] for x in bl[i:j]]:
                k = 'mat' if MAT.match(line) else 'txt'
                if runs and runs[-1][0] == k: runs[-1][1].append(line)
                else: runs.append([k, [line]])
            for k, lines in runs:
                if k == 'mat':
                    rows = ''
                    for line in lines:
                        m = MAT.match(line)
                        rows += '<tr><th scope="row">%s</th><td><ul>%s</ul></td></tr>' % (E(m.group(1)), ''.join('<li>%s</li>' % E(x.strip()[:1].upper() + x.strip()[1:]) for x in m.group(2).split(';') if x.strip()))
                    out.append('<table class="mats"><tbody>%s</tbody></table>' % rows)
                elif len(lines) >= 3 and all(len(x) <= 200 for x in lines): out.append(plus_list(autolink(x) for x in lines))
                else: out.append('<div class="prose">%s</div>' % ''.join('<p>%s</p>' % autolink(x) for x in lines))
            i = j; continue
        if t == 'li':
            items = []
            while i < len(bl) and bl[i][0] == 'li': items.append(autolink(bl[i][1])); i += 1
            out.append(plus_list(items)); continue
        if t == 'img': out.append('<figure class="fig">%s</figure>' % img(v))
        else: out.append('<%s>%s</%s>' % (t, autolink(sc(v)), t))
        i += 1
    return '\n'.join(out)
def split_sections(bl):
    """-> (title, lead_blocks, [(h2, blocks)])"""
    title, lead, secs, cur = None, [], [], None
    for b in bl:
        if b[0] == 'h1' and title is None: title = b[1]; continue
        if b[0] == 'h2': cur = [b[1], []]; secs.append(cur); continue
        (cur[1] if cur else lead).append(b)
    return title, lead, secs

# ------------------------------------------------------------------ shared chrome
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+Display:ital,wdth,wght@0,62.5..100,300..600;1,62.5..100,300..600&family=Libre+Franklin:ital,wght@0,400..600;1,400..600&display=swap" rel="stylesheet">'
         '<link href="https://fonts.googleapis.com/css2?family=Jost:wght@500&text=OIL%20%2B%20WATER&display=swap" rel="stylesheet">')
SPRITE = '''<svg width="0" height="0" style="position:absolute" aria-hidden="true"><symbol id="ow" viewBox="0 0 40 62"><rect x="1.5" y="1.5" width="37" height="59" fill="none" stroke="currentColor" stroke-width="2.2"/><circle cx="20" cy="17" r="10.5" fill="none" stroke="currentColor" stroke-width="2.4"/><path d="M7 34 L13.5 54 L20 39 L26.5 54 L33 34" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="miter"/></symbol></svg>'''
MISSION = [('Mission statement', 'mission-statement/'), ('Ingredients', 'ingredients/'), ('Packaging', 'packaging/'), ('Environment', 'environment/'), ('Community', 'community/'), ('Shipping footprint', 'sustainability/shipping/')]
INFO = [('About', 'about/'), ('Care + use', 'care-and-use/'), ('Shipping + returns', 'shipping-info/'), ('Ingredients glossary', 'ingredients-glossary/'), ('Stockists', 'stockists/'), ('Press', 'press/'), ('Contact', 'contact-us/')]
NAV_L = [('Shop', 'shop/', None), ('Mission', None, MISSION), ('Info', None, INFO)]
NAV_R = [('Events', 'events/', None), ('Journal', 'blog/', None)]
def nav_item(label, href, sub, cur):
    if sub:
        on = any(cur == h.strip('/') for _, h in sub)
        return '<div class="dd%s"><button type="button" aria-haspopup="true">%s</button><div class="dd-menu">%s</div></div>' % (
            ' cur' if on else '', label, ''.join('<a href="{R}%s"%s>%s</a>' % (h, ' aria-current="page"' if cur == h.strip('/') else '', l) for l, h in sub))
    return '<a href="{R}%s"%s>%s</a>' % (href, ' aria-current="page"' if cur.split('/')[0] == href.strip('/') else '', label)
def header(cur):
    cart = '<a href="%s/cart" target="_blank" rel="noopener">Cart</a>' % LIVE
    grp = lambda name, sub: '<div class="grp"><h4>%s</h4>%s</div>' % (name, ''.join('<a href="{R}%s">%s</a>' % (h, l) for l, h in sub))
    return ('<header class="header"><nav class="nav nav-l" aria-label="Primary">%s</nav>'
            '<a class="logo" href="{R}index.html" aria-label="Oil + Water home"><svg aria-hidden="true"><use href="#ow"/></svg><span>OIL + WATER</span></a>'
            '<nav class="nav nav-r" aria-label="Secondary">%s%s</nav>'
            '<button class="burger" type="button" aria-expanded="false" aria-controls="mmenu"><span class="o">Menu</span><span class="c">Close</span></button></header>'
            '<div class="mmenu" id="mmenu"><div class="top"><a href="{R}shop/">Shop</a><a href="{R}blog/">Journal</a><a href="{R}events/">Events</a></div>%s%s<div class="grp"><h4>Order</h4>%s</div></div>') % (
        ''.join(nav_item(l, h, s, cur) for l, h, s in NAV_L), ''.join(nav_item(l, h, s, cur) for l, h, s in NAV_R), cart, grp('Mission', MISSION), grp('Info', INFO), cart)
CREDITS = ('Product photography and press images: Oil + Water. Ingredient photos on the home page via Wikimedia Commons: argan fruit by gailhampshire (CC BY 2.0); '
           'cupuaçu by BjoernS (CC BY-SA 2.0 DE) and Forest &amp; Kim Starr (CC BY 3.0 US); carrot-seed umbel by Rouibi Dhia Eddine Nadjm (CC BY-SA 4.0); grapes by Rosendahl and chamomile by Rob Hille (public domain).')
def footer():
    col = lambda name, links: '<div><h4>%s</h4><ul>%s</ul></div>' % (name, ''.join('<li><a href="{R}%s">%s</a></li>' % (h, l) for l, h in links))
    return ('<footer class="footer" id="footer" data-theme="light"><div class="f-top"><p class="cta-line">Every order placed plants a tree.</p>'
            '<div class="f-sign"><p class="small">In partnership with <a href="https://onetreeplanted.org/" target="_blank" rel="noopener">One Tree Planted</a>, we’ve donated 572 native trees to reforestation in Brazil’s Atlantic Forest. $5 flat-rate carbon-neutral shipping; domestic orders over $75 ship free.</p>'
            '<form class="signup" data-demo><input type="email" name="email" autocomplete="email" placeholder="Your email, for news and events" aria-label="Email address" required><button type="submit">Join the list</button></form></div></div>'
            '<div class="f-cols">%s%s%s%s</div><div class="wordmark" aria-hidden="true">Oil + Water</div>'
            '<div class="legal"><span>&copy; <span id="yr">2026</span> Oil + Water, Brooklyn, New York</span><span>Vegan-friendly, cruelty-free, sustainably packaged</span><span><a href="{R}terms-conditions/">Terms</a><a href="{R}privacy-policy/">Privacy</a></span></div>'
            '<p class="credits">%s</p></footer>') % (
        col('Shop', [('Face', 'shop/#face'), ('Body', 'shop/#body'), ('Hair', 'shop/#hair'), ('Sets', 'shop/#sets'), ('Subscriptions', 'shop/#subscriptions'), ('Gift card', 'shop/gift-card/')]),
        col('Mission', MISSION[:5]), col('Info', [INFO[0], INFO[1], INFO[2], INFO[4], INFO[6]]),
        col('Studio', [('Events', 'events/'), ('Journal', 'blog/'), ('Press', 'press/'), ('Glossary', 'ingredients-glossary/'), ('Icons', 'icons/')]), CREDITS)
def page(path, title, body, cur='', desc='', cls=''):
    depth = 0 if path.endswith('.html') else path.count('/') + 1
    doc = '''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<title>%s</title><meta name="description" content="%s">
%s
<link rel="stylesheet" href="{R}assets/site.css"></head>
<body class="pg %s">%s%s<main id="top">%s</main>%s<script src="{R}assets/site.js" defer></script></body></html>''' % (
        E(title) + ' | Oil + Water', E(desc or 'Minimalist, unisex botanical skincare handcrafted in micro batches in Brooklyn, New York.'), FONTS, cls, SPRITE, header(cur), body, footer())
    out = os.path.join(ROOT, path, 'index.html') if not path.endswith('.html') else os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w').write(doc.replace('{R}', pref(depth)))
def crumbs(*items):
    return '<nav class="crumbs" aria-label="Breadcrumb">%s</nav>' % '<i aria-hidden="true">/</i>'.join('<a href="{R}%s">%s</a>' % (h, E(l)) if h else '<span>%s</span>' % E(l) for l, h in items)

# page heads: type only, type with a hanging photo plate, full-bleed photo with a notched title
def tcls(t): return 'mega' if len(t) <= 9 else ('mega sm' if len(t) <= 20 else 'h1')
def lede_html(lede): return '<p class="lede">%s</p>' % lede if lede else ''
def head_type(title, lede='', extra='', cls=''):
    return '<section class="ph ph-type %s"><div class="wrap"><h1 class="%s">%s</h1>%s%s</div></section>' % (cls, tcls(title), E(title), lede_html(lede), extra)
def head_plate(title, lede, src, extra='', alt=''):
    return '<section class="ph ph-plate"><div class="wrap"><div class="ph-txt"><h1 class="%s">%s</h1>%s%s</div><figure class="plate">%s</figure></div></section>' % ('mega' if len(title) <= 6 else tcls(title).replace('mega', 'mega sm').replace('sm sm', 'sm'), E(title), lede_html(lede), extra, img(src, alt, lazy=False))
def head_bleed(title, lede, src, extra=''):
    return '<section class="ph ph-bleed"><figure class="bleed">%s</figure><div class="wrap"><div class="notch"><h1 class="%s">%s</h1>%s%s</div></div></section>' % (img(src, '', lazy=False), 'mega sm' if len(title) <= 12 else 'h1', E(title), lede_html(lede), extra)
def nextup(a, b):
    return '<nav class="pn" aria-label="Next">%s</nav>' % ''.join('<a href="{R}%s"><small>%s</small><b>%s</b></a>' % (h, s, l) for s, l, h in (a, b))

# ------------------------------------------------------------------ products
def pcat(p): return (p['cats'] or ['gifts'])[0]
def prices(p): return sorted(set(v['price'] for v in p['variants']))
def card(p, feat=False):
    pr = prices(p)
    tagline = next((v for t, v in p['desc'] if t == 'p' and len(v) > 35 and not v.startswith('(') and not v.lower().startswith('please note')), '')
    tagline = re.split(r'(?<=[.!?])\s', tagline)[0]
    return '<a class="card%s" href="{R}shop/%s/" data-cats="%s"><div class="pic">%s</div><div class="cap"><h3>%s</h3><span class="pr">%s%s</span><p>%s</p></div></a>' % (
        ' feat' if feat else '', p['slug'], ' '.join(p['cats'] or ['gifts']), ''.join(img(x, p['title'] if k == 0 else '') for k, x in enumerate(p['images'][:2])),
        E(tc(p['raw'])), 'From ' if len(pr) > 1 else '', money(pr[0]), E(clip(tagline, 110)))
def build_shop():
    prods = [p for p in D['products'] if not p['sub']]; subs = [p for p in D['products'] if p['sub']]
    order = {'face': 0, 'body': 1, 'hair': 2, 'sets': 3}
    cats = [('all', 'All')] + [(c, c.title()) for c in ['face', 'body', 'hair', 'sets']] + [('subscriptions', 'Subscriptions'), ('gifts', 'Gift card')]
    chips = ''.join('<button class="chip" type="button" data-filter="%s">%s</button>' % c for c in cats)
    prods.sort(key=lambda p: (order.get(pcat(p), 9), p['order']))
    body = '''<section class="ph ph-type shop-head"><div class="wrap"><h1 class="mega">Shop</h1><p class="lede">Unisex formulas, handcrafted in micro batches in Brooklyn. Vegan-friendly, cruelty-free and sustainably packaged. $5 flat-rate carbon-neutral shipping; domestic orders over $75 ship free.</p><figure class="splash" aria-hidden="true">%s</figure></div></section>
<div class="filters"><div class="wrap">%s<span class="count" id="count" aria-live="polite"></span></div></div>
<div class="wrap grid-wrap"><div class="grid">%s</div></div>
<section class="sub-band"><div class="wrap"><div class="ex-head"><h2 class="h1">Never run out</h2><p class="lede">Save 12.5%% with an annual subscription, delivered every three months.</p></div><div class="grid">%s</div></div></section>''' % (
        img('assets/site/img028.jpg', '', lazy=False), chips, ''.join(card(p, p['slug'] == 'face-hair-oil') for p in prods), ''.join(card(p) for p in subs))
    page('shop', 'Shop', body, 'shop', 'Shop the full Oil + Water collection of botanical face, body and hair care.', 'shop')
def parse_ing(s):
    """'Argan oil*, grapeseed oil* (*organic)' -> [(name, [labels])], or None when it isn't a plain list."""
    legend = {}
    m = re.search(r'\(([*°^][^()]*)\)\s*\.?\s*$', s)
    if m:
        for part in m.group(1).split(','):
            part = part.strip()
            if part and part[0] in '*°^': legend[part[0]] = part[1:].strip()
        s = s[:m.start()].strip()
    items, depth, cur = [], 0, ''
    for ch in s:
        depth += (ch == '(') - (ch == ')')
        if ch == ',' and depth == 0: items.append(cur.strip()); cur = ''
        else: cur += ch
    if cur.strip(): items.append(cur.strip())
    out = []
    for it in items:
        mm = re.match(r'^(.*?)([*°^]*)$', it)
        name = re.sub(r'\bvitamin ([a-e])\b', lambda m: 'vitamin ' + m.group(1).upper(), mm.group(1).strip())
        out.append((name[:1].upper() + name[1:], [legend[c] for c in mm.group(2) if c in legend]))
    return out if len(out) >= 2 else None
def formula(ing):
    rows = parse_ing(ing)
    if not rows: return '<p>%s</p>' % autolink(ing)
    return '<table class="formula"><tbody>%s</tbody></table>' % ''.join('<tr><th scope="row">%s</th><td>%s</td></tr>' % (E(n), E(', '.join(l))) for n, l in rows)
ITEM = re.compile(r'^(\d+)\.\s+([^a-z]+?)(?:\s+-\s+([^a-z]*))?$')
def parse_product(p):
    size, flags, facts, intro, items = '', [], [], [], []
    cur = None
    for t, v in p['desc']:
        m = re.match(r'^(Skin(?:/hair)? types?|Scent profile):\s*(.+)$', v, re.I) if t == 'p' else None
        it = ITEM.match(v) if t == 'p' else None
        if t == 'p' and not size and re.match(r'^[\d./ ]+\s*(FL\.? ?OZ|OZ|G|ML)\b', v, re.I) and len(v) < 40: size = v
        elif t == 'p' and re.match(r'^\(.*\)$', v) and len(v) < 60: flags.append(v.strip('()'))
        elif m: facts.append((m.group(1).capitalize().replace(' profile', ''), m.group(2)))
        elif it: cur = {'name': it.group(2).strip(), 'sub': (it.group(3) or '').strip(), 'ps': [], 'ing': '', 'dirs': '', 'know': []}; items.append(cur)
        elif v.strip('_ ') == '': cur = None if cur else cur
        elif cur is not None and t == 'p': cur['ps'].append(v)
        else: intro.append([t, v])
    one = {'ing': '', 'dirs': '', 'know': []}; tgt = one; quotes = []
    b = p['body']; i = 0
    while i < len(b):
        t, v = b[i]
        g = re.match(r'^\d+\.\s+([^a-z]+)$', v) if t == 'p' else None
        if g: tgt = next((x for x in items if x['name'].lower() == g.group(1).strip().lower()), one)
        elif t == 'p' and v.lower().startswith('ingredients:'): tgt['ing'] = v.split(':', 1)[1].strip()
        elif t == 'p' and v.lower().startswith('directions:'): tgt['dirs'] = v.split(':', 1)[1].strip()
        elif t == 'h3' and i + 1 < len(b) and b[i + 1][0] == 'p' and b[i + 1][1].startswith('—'): quotes.append((v.strip('"“” '), b[i + 1][1].lstrip('— ').strip())); i += 1
        elif t != 'img': tgt['know'].append(v)
        i += 1
    return size, flags, facts, intro, items, one, quotes
def care(t): return autolink(t).replace('CARE AND USE', '<a href="{R}care-and-use/">Care + use</a>')
def desc_html(intro):
    out, i = [], 0
    while i < len(intro):
        t, v = intro[i]
        if t == 'li':
            li = []
            while i < len(intro) and intro[i][0] == 'li': li.append(autolink(intro[i][1])); i += 1
            out.append(plus_list(li)); continue
        out.append('<p>%s</p>' % care(v)); i += 1
    return ''.join(out)
def use_html(g):
    out = ''
    if g['dirs']: out += '<h3>Directions</h3><p>%s</p>' % autolink(g['dirs'])
    if g['know']: out += '<h3>Good to know</h3>%s' % ''.join('<p>%s</p>' % care(v) for v in g['know'])
    return out
def build_products():
    for p in D['products']:
        size, flags, facts, intro, items, one, quotes = parse_product(p)
        pr = prices(p); vs = p['variants']
        price = money(pr[0]) + ('' if len(pr) == 1 else '–' + money(pr[-1]))
        specs = [('Category', ', '.join(p['cats']).capitalize() or 'Gift')]
        if size: specs.append(('Size', size.lower()))
        if flags: specs.append(('Formula', ', '.join(f.capitalize() for f in flags)))
        specs += facts
        variants = ''
        if len(vs) > 1:
            variants = '<table class="variants"><tbody>%s</tbody></table>' % ''.join('<tr><th scope="row">%s</th><td>%s</td></tr>' % (E(next(iter(v['attrs'].values()), 'Option %d' % (k + 1))), money(v['price'])) for k, v in enumerate(vs))
        ims = p['images'] or []
        gal = ''.join('<figure>%s</figure>' % img(x, p['title'] if k == 0 else '', lazy=k > 0) for k, x in enumerate(ims))
        sub_link = ''
        if not p['sub']:
            s = PRODUCTS.get(p['slug'] + '-annual-subscription')
            if s: sub_link = '<a class="link" href="{R}shop/%s/">Subscribe and save 12.5%%</a>' % s['slug']
        buy = '<div class="buy"><a class="btn" href="%s/shop/%s" target="_blank" rel="noopener">%s</a>%s<p class="fine">Opens the Oil + Water store in a new tab to finish your order.</p></div>' % (LIVE, p['slug'], 'Subscribe' if p['sub'] else 'Add to cart', sub_link)
        sheet = ''
        if items:
            rows = ''
            for k, g in enumerate(items):
                o = BY_RAW.get(g['name'].lower())
                inner = ''.join('<p>%s</p>' % care(v) for v in g['ps'])
                if g['ing']: inner += '<h3>Ingredients</h3>' + formula(g['ing'])
                inner += use_html(g)
                if o: inner += '<p><a class="link" href="{R}shop/%s/">See %s on its own</a></p>' % (o['slug'], E(tc(g['name'])))
                rows += '<details%s><summary><span class="n">%d</span><span class="t">%s</span><span class="s">%s</span></summary><div class="in">%s</div></details>' % (' open' if k == 0 else '', k + 1, E(tc(g['name'])), E(g['sub'].lower().replace(' - ', ', ')), inner)
            tail = ''.join('<p>%s</p>' % care(v) for v in one['know'])
            sheet = '<section class="sheet set"><div class="wrap"><h2 class="h2">In this set</h2><div class="acc">%s</div>%s</div></section>' % (rows, '<div class="prose">%s</div>' % tail if tail else '')
        elif one['ing'] or one['dirs'] or one['know']:
            sheet = '<section class="sheet"><div class="wrap">%s<div class="sh-use">%s</div></div></section>' % ('<div class="sh-ing"><h2 class="h2">Ingredients</h2>%s</div>' % formula(one['ing']) if one['ing'] else '', use_html(one))
        qs = ''
        if quotes: qs = '<section class="quotes"><div class="wrap">%s</div></section>' % ''.join('<blockquote class="q"><p>“%s”</p><cite>%s</cite></blockquote>' % (E(q), E(a)) for q, a in quotes)
        rel = []
        for t in p['tags']:
            m = re.match(r'suggest with (.+)', t)
            if m:
                for o in D['products']:
                    if not o['sub'] and o['slug'] != p['slug'] and o['raw'].lower() == m.group(1).lower() and o not in rel: rel.append(o)
        for o in D['products']:
            if len(rel) >= 4: break
            if not o['sub'] and o['slug'] != p['slug'] and o not in rel and (set(o['cats']) & set(p['cats'])): rel.append(o)
        more = '<section class="more"><div class="wrap"><h2 class="h2">Pairs well with</h2><div class="grid">%s</div></div></section>' % ''.join(card(o) for o in rel[:4]) if rel else ''
        body = '''<article class="pdp"><div class="wrap pdp-head">%s<div class="pdp-title"><h1 class="h1">%s</h1><p class="pdp-price">%s</p></div><dl class="specs">%s</dl></div>
<div class="wrap pdp-grid"><div class="gal n%d">%s</div><div class="pinfo"><div class="desc">%s</div>%s%s<ul class="assure"><li>Handcrafted in Brooklyn</li><li>Carbon-neutral shipping</li><li>Every order plants a tree</li></ul></div></div>%s</article>%s%s''' % (
            crumbs(('Shop', 'shop/'), (tc(p['raw']), None)), E(tc(p['raw'])), price, ''.join('<div><dt>%s</dt><dd>%s</dd></div>' % (E(k), E(v)) for k, v in specs),
            len(ims), gal, desc_html(intro), variants, buy, sheet, qs, more)
        page('shop/' + p['slug'], tc(p['raw']), body, 'shop', clip(' '.join(v for t, v in intro if t == 'p'), 160), 'pdp-page')

# ------------------------------------------------------------------ journal
def post_meta(p, long=False):
    return '<p class="meta"><time datetime="%s">%s</time>%s</p>' % (p['date'], nice(fdate(iso=p['date']), long), '<span>%s</span>' % E(', '.join(p['cats']).capitalize()) if p['cats'] else '')
def build_blog():
    ps = D['posts']; f = ps[0]
    stories = ''.join('<a class="story" href="{R}blog/%s/"><div class="st-img">%s</div>%s<h3>%s</h3><p>%s</p></a>' % (p['slug'], img(p['hero'], ''), post_meta(p), E(p['title']), E(clip(whole(p['excerpt']), 190))) for p in ps[1:])
    body = head_type('Journal', 'Skincare tips, DIY and wellness, written in the studio.') + '''<section class="wrap lead-story"><a class="ls-img" href="{R}blog/%s/" tabindex="-1" aria-hidden="true">%s</a><div class="ls-txt">%s<h2 class="h2"><a href="{R}blog/%s/">%s</a></h2><p>%s</p><a class="link" href="{R}blog/%s/">Read the story</a></div></section>
<section class="wrap stories">%s</section>''' % (f['slug'], img(f['hero'], '', lazy=False), post_meta(f), f['slug'], E(f['title']), E(whole(f['excerpt'])), f['slug'], stories)
    page('blog', 'Journal', body, 'blog', 'Skincare tips, DIY and wellness from the Oil + Water journal.', 'blog')
    for k, p in enumerate(ps):
        older = ps[k + 1] if k + 1 < len(ps) else ps[0]; newer = ps[k - 1] if k else ps[-1]
        art = blocks_html([b for b in p['body'] if not (b[0] == 'img' and b[1] == p['hero'])])
        big = meta(p['hero'])[0] >= 1300
        side = '<aside class="post-side">%s%s</aside>' % ('<h2>Filed under</h2><p>%s</p>' % E(', '.join(p['tags'])) if p['tags'] else '', '<p><a class="link" href="{R}blog/">All stories</a></p>')
        body = '''<article class="post"><header class="post-head"><div class="wrap">%s<h1 class="h1">%s</h1>%s</div></header>
<figure class="%s">%s</figure><div class="wrap post-grid">%s<div class="article">%s</div></div></article>%s''' % (
            crumbs(('Journal', 'blog/'), (p['title'], None)), E(p['title']), post_meta(p, True), 'bleed' if big else 'wrap post-fig', img(p['hero'], p['title'], lazy=False), side, art,
            nextup(('Older', E(older['title']), 'blog/%s/' % older['slug']), ('Newer', E(newer['title']), 'blog/%s/' % newer['slug'])))
        page('blog/' + p['slug'], p['title'], body, 'blog', clip(whole(p['excerpt']), 160), 'post-page')

# ------------------------------------------------------------------ about + mission pages
def build_about():
    title, lead, secs = split_sections(D['pages']['about'])
    out = ''
    for h, bl in secs:
        pic = next((b[1] for b in bl if b[0] == 'img'), None)
        txt = [v for t, v in bl if t != 'img']
        paras = ''.join('<p>%s</p>' % autolink(v) for v in txt if v != 'Erika Martins')
        sign = '<p class="sign">Erika Martins</p>' if 'Erika Martins' in txt else ''
        out += '<section class="chap%s"><div class="wrap"><h2 class="h1">%s</h2><div class="txt">%s%s</div>%s</div></section>' % (' pic' if pic else '', E(sc(h)), paras, sign, '<figure>%s</figure>' % img(pic, sc(h)) if pic else '')
    body = head_plate('About', 'Oil + Water is founded on the vision of a simpler, cleaner, more sustainable approach to skincare. Everything is made by hand, in small batches, in our Brooklyn studio.', 'assets/site/img092.jpg', alt='Erika Martins, founder of Oil + Water') + out + \
        nextup(('The products', 'Shop the collection', 'shop/'), ('What we stand for', 'Read our mission', 'mission-statement/'))
    page('about', 'About', body, 'about', 'Oil + Water was founded on the vision of a simpler, cleaner, more sustainable approach to skincare.', 'about')
def sec(h, inner, cls=''):
    return '<section class="pr-sec %s"><div class="wrap"><h2 class="h2">%s</h2><div class="pr-body">%s</div></div></section>' % (cls, E(sc(h)), inner)
def first(bl, kind): return next((v for t, v in bl if t == kind), '')
def build_principles():
    P = D['pages']
    # ingredients
    t, lead, secs = split_sections(P['ingredients'])
    page('ingredients', 'Ingredients', head_type('Ingredients', 'Simple, minimally processed, ethically sourced: what we put in, and what we leave out.') + ''.join(sec(h, rich(bl)) for h, bl in secs) +
         nextup(('Look something up', 'Ingredients glossary', 'ingredients-glossary/'), ('What holds it', 'Packaging', 'packaging/')), 'ingredients', 'How Oil + Water sources and formulates its ingredients.', 'principles')
    # packaging
    t, lead, secs = split_sections(P['packaging'])
    page('packaging', 'Packaging', head_type('Packaging', E(' '.join(v for tt, v in lead if tt in ('h3', 'p')))) + ''.join(sec(h, rich(bl)) for h, bl in secs) +
         nextup(('What goes in', 'Ingredients', 'ingredients/'), ('After it leaves the studio', 'Shipping footprint', 'sustainability/shipping/')), 'packaging', 'Our goal: divert 100% of our skincare packaging from the landfill.', 'principles')
    # environment
    t, lead, secs = split_sections(P['environment'])
    ph = [b[1] for b in P['environment'] if b[0] == 'img']
    firstsec = secs[0][1]
    parts, cur = [], None
    for tt, v in firstsec:
        if tt == 'h3': cur = [v, []]; parts.append(cur)
        elif tt == 'p' and cur and not v.lower().startswith('photo credit'): cur[1].append(v)
    stats = '<div class="wrap"><div class="stat-row"><div class="stat"><b>572</b><span>native trees planted so far</span></div><div class="stat"><b>1:1</b><span>one tree for every order</span></div><div class="stat"><b>$5</b><span>flat-rate carbon-neutral shipping</span></div></div></div>'
    body = ''
    for k, (h, ps) in enumerate([x for x in parts if x[1]]):
        pic = '<figure class="fig">%s<figcaption>Photo: One Tree Planted</figcaption></figure>' % img(ph[0], 'Reforestation site in Brazil') if k == 0 and ph else ''
        body += sec(h, '<div class="prose">%s</div>%s' % (''.join('<p>%s</p>' % autolink(x) for x in ps), pic))
    for h, bl in secs[1:]: body += sec(h, rich(bl))
    page('environment', 'Environment', head_bleed('Environment', E(first(firstsec, 'h3')), ph[1] if len(ph) > 1 else ph[0]) + stats + body +
         nextup(('Who we serve', 'Community', 'community/'), ('What holds it', 'Packaging', 'packaging/')), 'environment', 'Reforestation in Brazil with One Tree Planted.', 'principles')
    # community
    t, lead, secs = split_sections(P['community'])
    cp = [b[1] for b in P['community'] if b[0] == 'img']
    body = sec('One for three', rich([b for b in lead if b[0] == 'p']))
    for h, bl in secs: body += sec(h, rich([b for b in bl if b[0] != 'img']))
    page('community', 'Community', head_plate('Community', E(first(lead, 'h3')), cp[0], alt='Hands holding a bar of Oil + Water soap') + body +
         nextup(('What we give back', 'Environment', 'environment/'), ('The whole picture', 'Mission statement', 'mission-statement/')), 'community', 'One soap donated for every three sold.', 'principles')
    # care + use
    ps = [v for tt, v in P['care-and-use'] if tt == 'p']
    page('care-and-use', 'Care and Use', head_type('Care + use', autolink(ps[0])) + '<section class="tips"><div class="wrap"><ul>%s</ul></div></section>' % ''.join('<li>%s</li>' % autolink(s) for s in ps[1:]) +
         nextup(('Questions', 'Contact us', 'contact-us/'), ('Getting it to you', 'Shipping + returns', 'shipping-info/')), 'care-and-use', 'How to keep your natural skincare fresh and effective.', 'principles')
    # shipping + returns
    groups, cur = [], None
    for b in P['shipping-info']:
        if b[0] == 'h1': groups.append([b[1], []]); cur = groups[-1]; continue
        if b[0] == 'h3': cur[1].append([b[1], []]); continue
        if cur and cur[1]: cur[1][-1][1].append(b)
    out = ''
    for h, items in groups:
        out += sec(h, '<div class="acc">%s</div>' % ''.join('<details%s><summary><span class="t">%s</span></summary><div class="in">%s</div></details>' % (' open' if i == 0 else '', E(sc(a)), ''.join('<p>%s</p>' % autolink(v) for tt, v in b if tt == 'p')) for i, (a, b) in enumerate(items)))
    page('shipping-info', 'Shipping and Returns', head_type('Shipping + returns', '$5 flat-rate carbon-neutral shipping. Domestic orders over $75 ship free.') + out, 'shipping-info', 'Shipping services, returns policy and order processing.', 'principles')
    # shipping footprint
    t, lead, secs = split_sections(P['sustainability__shipping'])
    sp = [b[1] for b in P['sustainability__shipping'] if b[0] == 'img']
    page('sustainability/shipping', 'Shipping Footprint', head_bleed('Shipping footprint', E(first(lead, 'h3')), sp[0]) + ''.join(sec(h, rich([b for b in bl if b[0] != 'img'])) for h, bl in secs) +
         nextup(('Rates and timing', 'Shipping + returns', 'shipping-info/'), ('What holds it', 'Packaging', 'packaging/')), 'sustainability/shipping', 'Carbon-neutral, plastic-free shipping.', 'principles')
    # mission statement
    items, cur = [], None
    for tt, v in P['mission-statement']:
        if tt == 'h2': cur = [v, '']; items.append(cur)
        elif tt == 'p' and cur and v != 'Learn More': cur[1] = v
    links = {'ENVIRONMENT': 'environment/', 'INGREDIENTS': 'ingredients/', 'COMMUNITY': 'community/'}
    pan = ''.join('<div class="mi"><h2 class="h2">%s</h2><p>%s</p><a class="link" href="{R}%s">More on %s</a></div>' % (E(sc(h)), autolink(p), links.get(h, 'about/'), E(h.lower())) for h, p in items)
    page('mission-statement', 'Mission Statement', head_type('Mission statement', E(first(P['mission-statement'], 'h3').rstrip(':') + '.')) + '<div class="wrap"><div class="mission3">%s</div></div>' % pan, 'mission-statement', 'Our mission is three-fold: environment, ingredients and community.', 'principles')

# ------------------------------------------------------------------ glossary
def build_glossary():
    bl = D['pages']['ingredients-glossary']
    note = next((v for t, v in bl if t == 'h3' and 'bear with' in v), '')
    terms, cur = [], None
    for t, v in bl:
        if t == 'h3' and 'bear with' not in v: cur = {'name': v, 'ps': []}; terms.append(cur)
        elif t == 'p' and cur: cur['ps'].append(v)
    by = {}
    for tm in terms: by.setdefault(tm['name'][0].upper(), []).append(tm)
    az = ''.join(('<a href="#L%s">%s</a>' % (c, c)) if c in by else ('<span class="off" aria-hidden="true">%s</span>' % c) for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ')  # letters with no entries yet are not links
    out = ''
    for c in sorted(by):
        ts = ''
        for tm in sorted(by[c], key=lambda x: x['name'].lower()):
            ps = tm['ps']; cert = ps[0] if ps and len(ps[0]) < 120 else ''
            rest = ps[1:] if cert else ps
            find = [x for x in rest if x.lower().startswith('find it')]
            body = [x for x in rest if not x.lower().startswith('find it')]
            ts += '<div class="term"><h3>%s</h3>%s%s%s</div>' % (E(sc(tm['name'])), '<span class="cert">%s</span>' % E(sc(cert)) if cert else '', ''.join('<p>%s</p>' % autolink(x) for x in body), ''.join('<p class="find">%s</p>' % autolink(x) for x in find))
        out += '<section class="gl-sec"><h2 class="gl-letter" id="L%s">%s</h2><div class="gl-terms">%s</div></section>' % (c, c, ts)
    page('ingredients-glossary', 'Ingredients Glossary', head_plate('Ingredients glossary', E(note), 'assets/site/img055.jpg') + '<div class="az-bar"><nav class="az wrap" aria-label="A to Z">%s</nav></div><div class="wrap gl">%s</div>' % (az, out),
         'ingredients-glossary', 'A glossary of the ingredients used in Oil + Water products.', 'glossary')

# ------------------------------------------------------------------ press, stockists, events, reviews
def build_press():
    bl = D['pages']['press']; intro = [v for t, v in bl[1:3]]
    items, cur = [], None
    for t, v in bl[3:]:
        if t == 'img': cur = {'img': v, 'title': None, 'ps': []}; items.append(cur)
        elif cur is not None:
            if cur['title'] is None: cur['title'] = v
            else: cur['ps'].append(v)
    rows = ''
    for k, it in enumerate(items):
        link = D['press_links'][k] if k < len(D['press_links']) else ''
        host = re.sub(r'^https?://(www\.)?', '', link).split('/')[0]
        rows += '<article class="press-i"><p class="src">%s</p><div class="tx"><h3>%s</h3><p>%s</p>%s</div><figure>%s</figure></article>' % (
            E(host or 'Press'), E(sc(it['title'])), E(' '.join(it['ps'])), '<a class="link" href="%s" target="_blank" rel="noopener">%s</a>' % (E(link), 'Watch the video' if 'youtu' in link else 'Read the article') if link else '', img(it['img'], ''))
    page('press', 'Press', head_type('Press', autolink(intro[0]), '<p class="ph-note">%s</p>' % autolink(intro[1])) + '<section class="press-list"><div class="wrap">%s</div></section>' % rows, 'press', 'Reviews and features about Oil + Water.', 'press')
def build_stockists():
    bl = [v for t, v in D['pages']['stockists'] if t == 'p']
    note = bl[0]; items, cur, mode = [], None, ''
    for v in bl[1:]:
        if v.isupper() and len(v) < 40: cur = {'name': v, 'type': '', 'addr': [], 'carry': ''}; items.append(cur); mode = 'type'; continue
        if mode == 'type': cur['type'] = v; mode = 'addr'
        elif v.lower().startswith('products carried'): mode = 'carry'
        elif mode == 'addr': cur['addr'].append(v)
        elif mode == 'carry': cur['carry'] = v
    rows = ''.join('<tr><th scope="row"><b>%s</b><span>%s</span></th><td data-l="Address">%s</td><td data-l="Carries">%s</td></tr>' % (E(tc(i['name'])), E(i['type'].replace('located at:', '').strip(': ')), '<br>'.join(E(a) for a in i['addr']), E(i['carry'])) for i in items)
    page('stockists', 'Stockists', head_plate('Stockists', 'Oil + Water, on a shelf near you.', 'assets/site/img065.jpg') +
         '<div class="wrap"><p class="note">%s</p><table class="stk"><thead><tr><th scope="col">Stockist</th><th scope="col">Address</th><th scope="col">Carries</th></tr></thead><tbody>%s</tbody></table></div>' % (autolink(note.strip('*')), rows), 'stockists', 'Where to find Oil + Water products.', 'stockists')
def build_events():
    ev = sorted(D['events'], key=lambda e: e['start'] or 0, reverse=True)
    when = lambda d: '%d %s %d' % (d.day, d.strftime('%b'), d.year)
    cards = ''
    for e in ev:
        d = fdate(ms=e['start'])
        cards += '<a class="ev" href="{R}events/%s/"><figure>%s</figure><time datetime="%s">%s</time><h3>%s</h3><p class="where">%s</p><p>%s</p></a>' % (e['slug'], img(e['img'], '') if e['img'] else '', d.strftime('%Y-%m-%d'), when(d), E(e['title']), E(', '.join(e['addr']) or 'Brooklyn, NY'), E(e['excerpt']))
    page('events', 'Events', head_type('Events', 'Pop-ups, workshops and brand showcases. Nothing is scheduled right now; join the list at the foot of the page to hear first.') + '<section class="wrap ev-grid">%s</section>' % cards, 'events', 'Oil + Water events.', 'events')
    for e in ev:
        d = fdate(ms=e['start'])
        body = '<article class="post"><header class="post-head"><div class="wrap">%s<h1 class="h1">%s</h1><p class="meta"><time datetime="%s">%s</time><span>%s</span></p></div></header><div class="wrap ev-detail"><figure>%s</figure><p class="lede">%s</p></div></article>' % (
            crumbs(('Events', 'events/'), (e['title'], None)), E(e['title']), d.strftime('%Y-%m-%d'), nice(d, True), E(', '.join(e['addr'])), img(e['img'], e['title'], lazy=False) if e['img'] else '', E(e['excerpt']))
        page('events/' + e['slug'], e['title'], body, 'events', e['excerpt'], 'post-page')
def build_reviews():
    ttl = {'emulsifying-balm': 'Emulsifying Balm', 'face-hair-oil': 'Face + Hair Oil', 'lip-tint': 'Lip Tint'}
    for slug, qs in D['testimonials'].items():
        p = PRODUCTS[slug]
        wall = ''.join('<blockquote class="wq"><p>“%s”</p><cite>%s%s</cite></blockquote>' % (E(q['quote'].strip('"“” ')), E(q['by'].lstrip('— ') or q['name']), '' if not q['meta'] else '<span>%s</span>' % E(q['meta'])) for q in qs)
        hero = head_plate(ttl[slug], 'What customers say.', p['images'][0], '<a class="btn" href="{R}shop/%s/">Shop %s</a>' % (slug, E(ttl[slug])), ttl[slug])
        page(slug, ttl[slug] + ' reviews', hero.replace('class="plate"', 'class="plate tint"') + '<section class="wrap wall">%s</section>' % wall, 'shop', 'Customer reviews of %s.' % ttl[slug], 'reviews')
def build_sets():
    sets = [p for p in D['products'] if 'sets' in p['cats'] and not p['sub']]
    page('better-together', 'Better Together', head_type('Better together', 'Sets and bundles, ready to give or to keep.') + '<div class="wrap"><div class="grid">%s</div></div>' % ''.join(card(p) for p in sets), 'shop', 'Sets and bundles from Oil + Water.', 'shop')

# ------------------------------------------------------------------ forms, legal, gift guides, misc
def fld(label, attrs='', tag='input'):
    return '<label class="fld"><span>%s</span><%s %s>%s</label>' % (label, tag, attrs, '</textarea>' if tag == 'textarea' else '')
def build_contact():
    bl = [v for t, v in D['pages']['contact-us'] if t == 'p']
    lines = []
    for v in bl:
        m = re.match(r'^(.*?) - (\S+@\S+)(.*)', v)
        if m: lines.append('<div><h3>%s</h3><a href="mailto:%s">%s</a></div>' % (E(sc(m.group(1))), E(m.group(2)), E(m.group(2))))
    phone = next((v for v in bl if re.match(r'^\(\d{3}\)', v)), '')
    form = '<form class="form" data-demo><div class="two">%s%s</div>%s%s<button class="btn" type="submit">Send message</button><p class="ok" role="status">Message noted. This prototype form doesn’t send yet; it will once it’s connected to the studio inbox.</p></form>' % (
        fld('Name', 'name="name" autocomplete="name" required'), fld('Email', 'type="email" name="email" autocomplete="email" required'), fld('Subject', 'name="subject"'), fld('Message', 'name="message" required', 'textarea'))
    body = head_type('Contact us', E(bl[-1])) + '<section class="contact"><div class="wrap"><div class="cl">%s<div><h3>Phone</h3><a href="tel:%s">%s</a></div></div><div class="cf">%s</div></div></section><figure class="bleed">%s</figure>' % (
        ''.join(lines), re.sub(r'\D', '', phone), E(phone), form, img('assets/site/img098.jpg', ''))
    page('contact-us', 'Contact Us', body, 'contact-us', 'Get in touch with Oil + Water.', 'contact')
def build_legal():
    for key, name, path in [('terms-conditions', 'Terms and Conditions', 'terms-conditions'), ('privacy-policy', 'Privacy Policy', 'privacy-policy')]:
        heads, out, n = [], [], 0
        for t, v in D['pages'][key]:
            if t == 'h1': continue
            if t in ('h2', 'h3') and len(v) < 90: n += 1; heads.append((n, v)); out.append(('%s id="s%d"' % (t, n), t, v))
            else: out.append((t, t, v))
        body, buf = '', []
        for a, t, v in out:
            if t == 'li': buf.append(v); continue
            if buf: body += '<ul>%s</ul>' % ''.join('<li>%s</li>' % autolink(x) for x in buf); buf = []
            if t == 'img': continue
            body += '<%s>%s</%s>' % (a, autolink(sc(v) if t in ('h2', 'h3', 'h4') else v), t)
        if buf: body += '<ul>%s</ul>' % ''.join('<li>%s</li>' % autolink(x) for x in buf)
        toc = ''.join('<a href="#s%d">%s</a>' % (k, E(sc(h))) for k, h in heads[:24])
        page(path, name, head_type(name) + '<div class="wrap legal-grid"><nav class="toc" aria-label="On this page">%s</nav><div class="legal-body">%s</div></div>' % (toc, body), path, name, 'legalpage')
def build_gift(key, path, name):
    bl = D['pages'][key]
    lead = [v for t, v in bl[:6] if t in ('h2', 'h3')]
    items, cur = [], None
    for t, v in bl:
        if t == 'img': cur = {'img': v, 'title': '', 'ps': []}; items.append(cur)
        elif cur is not None:
            if t == 'h3' and not cur['title']: cur['title'] = v
            elif t == 'p': cur['ps'].append(v)
    heroimg = items[0]['img'] if items and not items[0]['title'] else None
    items = [i for i in items if i['title']]
    def slug_for(t):
        t = t.lower()
        for p in D['products']:
            if p['raw'].lower() in t.replace('soap subscription', 'sea clay soap annual subscription') and (('subscription' in t) == p['sub']): return p['slug']
        return ''
    rows = ''
    for it in items:
        s = slug_for(it['title'])
        nm, _, pr = it['title'].partition(' - ')
        rows += '<a class="gi" href="{R}shop/%s">%s<div class="gcap"><h3>%s</h3><span>%s</span></div><p>%s</p></a>' % (s + '/' if s else '', img(it['img'], nm), E(nm), E(pr), E(' '.join(it['ps'])))
    page(path, name, head_plate(name, E(lead[0]) if lead else '', heroimg or items[0]['img'], '<p class="ph-note">%s</p>' % E(lead[1]) if len(lead) > 1 else '') + '<section class="guide"><div class="wrap">%s</div></section>' % rows, 'shop', name, 'guide')
def build_valentine():
    bl = D['pages']['valentine']
    h1 = bl[0][1].replace('<3', '♥'); p = bl[1][1] if len(bl) > 1 else ''
    form = '<form class="form" data-demo><div class="two">%s%s</div>%s%s<button class="btn" type="submit">Register</button><p class="ok" role="status">Registered. This prototype form doesn’t send anything yet.</p></form>' % (
        fld('First name', 'name="first" autocomplete="given-name" required'), fld('Last name', 'name="last" autocomplete="family-name" required'), fld('Email', 'type="email" name="email" autocomplete="email" required'), fld('Mailing address', 'name="address" autocomplete="street-address" required'))
    body = '<section class="val"><div class="wrap"><div class="val-l"><h1 class="mega sm">%s</h1><p class="lede">%s</p></div><div class="val-r">%s</div><figure class="val-pic">%s</figure></div></section>' % (E(sc(h1)), E(p), form, img('assets/site/img094.jpg', 'Sea Clay Soap in its box', lazy=False))
    page('valentine', 'Valentine’s Day', body, 'shop', 'Register for your special Oil + Water Valentine’s Day soap.', 'forms')
def build_thanks():
    bl = D['pages']['thank-you']; h3 = [v for t, v in bl if t == 'h3']; ph = next(b[1] for b in bl if b[0] == 'img')
    body = head_bleed(bl[0][1], E(' '.join(h3[:2])), ph) + '<section class="ty"><div class="wrap"><h2 class="h2">%s</h2><p class="lede">%s</p><div class="btns"><a class="btn" href="{R}care-and-use/">Read the care + use guide</a><a class="btn line" href="{R}shop/">Keep shopping</a></div></div></section>' % (E(sc(first(bl, 'h2'))), E(h3[-1]))
    page('thank-you', 'Thank You', body, 'shop', 'Thank you for your purchase.', 'forms')
def build_icons():
    page('icons', 'Icons', head_type('Icons', 'The six marks we use for what our products are and how they’re packed.') + '<div class="wrap"><div class="icon-grid">%s</div></div>' % ''.join('<div>%s</div>' % img(i, '') for i in D['icons']), 'icons', 'Oil + Water icon set.', 'values')

# ------------------------------------------------------------------ home
def explore_html():
    hb = D['pages']['home']
    i = next(k for k, b in enumerate(hb) if b[0] == 'h2' and 'PHILOSOPHY' in b[1])
    phil, k = [], i + 1
    while k < len(hb) and hb[k][0] != 'h2':
        if hb[k][0] == 'img' and k + 1 < len(hb) and hb[k + 1][0] == 'h3': phil.append((hb[k][1], hb[k + 1][1])); k += 1
        k += 1
    ig = [b[1] for b in hb[hb.index(next(b for b in hb if b[0] == 'h2' and 'CONNECT' in b[1])):] if b[0] == 'img']
    life = list(dict.fromkeys([b[1] for b in hb[:12] if b[0] == 'img'][1:]))[:4]
    tree = next(v for t, v in hb if t == 'h3' and 'One Tree Planted' in v)
    sets = [PRODUCTS[x] for x in ('complete-facial-care-set', 'daily-facial-care-set', 'body-care-set', 'clay-mask-set')]
    labels = [('Body', 'shop/#body'), ('Face + hair', 'shop/#face'), ('Soaps', 'shop/#body'), ('Ingredients', 'ingredients/')]
    mos = ''.join('<a class="mo mo%d" href="{R}%s">%s<span>%s</span></a>' % (n, l[1], img(x, ''), l[0]) for n, (x, l) in enumerate(zip(life, labels)))
    ph = ''.join('<li>%s<p>%s</p></li>' % (img(a, ''), E(b)) for a, b in phil)
    igs = ''.join('<a href="https://www.instagram.com/oilandwaterbk/" target="_blank" rel="noopener">%s</a>' % img(x, 'Oil + Water on Instagram') for x in ig)
    out = ('<section class="explore" id="explore" data-theme="light">'
           '<div class="wrap ex-intro"><h2 class="h1">Minimalist, unisex botanical formulas</h2><p class="lede">Handcrafted in micro batches in Brooklyn, New York. Vegan-friendly, cruelty-free, and sustainably packaged.</p></div>'
           '<div class="wrap mosaic">%s</div>'
           '<div class="wrap ex-sets"><div class="ex-head"><h2 class="h2">Featured sets</h2><a class="link" href="{R}shop/#sets">See all sets</a></div><div class="grid">%s</div></div>'
           '<div class="phil"><div class="wrap"><h2 class="h2">The Oil + Water philosophy</h2><ul>%s</ul></div></div>'
           '<div class="tree"><div class="wrap">%s<p>%s</p></div></div>'
           '<div class="wrap ex-head ig-head"><h2 class="h2">Connect with us</h2><a class="link" href="https://www.instagram.com/oilandwaterbk/" target="_blank" rel="noopener">@oilandwaterbk on Instagram</a></div><div class="ig">%s</div></section>') % (
        mos, ''.join(card(x) for x in sets), ph, img('assets/site/img079.png', 'One Tree Planted'), E(tree.replace('304 trees', '572 trees')), igs)
    return out.replace('{R}', '')
def patch_home():
    """index.html is hand-written; only the marked blocks are regenerated."""
    p = os.path.join(ROOT, 'index.html'); s = open(p).read()
    for name, htm in (('fonts', FONTS), ('chrome', header('index.html')), ('explore', explore_html()), ('footer', footer())):
        s, n = re.subn(r'<!-- build:%s -->.*?<!-- /build:%s -->' % (name, name), lambda m: '<!-- build:%s -->%s<!-- /build:%s -->' % (name, htm.replace('{R}', ''), name), s, flags=re.S)
        assert n == 1, 'index.html is missing the build:%s markers' % name
    open(p, 'w').write(s)

# ------------------------------------------------------------------ run
if __name__ == '__main__':
    build_shop(); build_products(); build_blog(); build_about(); build_principles(); build_glossary(); build_press(); build_stockists()
    build_events(); build_reviews(); build_sets(); build_contact(); build_legal()
    build_gift('mothers-day-gift-guide', 'mothers-day-gift-guide', 'Mother’s Day Gift Guide'); build_valentine(); build_thanks(); build_icons()
    patch_home()
    n = sum(1 for r, d, f in os.walk(ROOT) for x in f if x == 'index.html' and '_build' not in r and '_backup' not in r)
    print('pages written:', n)
