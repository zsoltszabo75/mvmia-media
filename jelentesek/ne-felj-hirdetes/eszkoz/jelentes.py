# -*- coding: utf-8 -*-
# MVMIA – „Ne félj!” Facebook-hirdetés: napi PDF-jelentés készítője
# Készült: 2026.12.07. – az adatok/ÉÉÉÉ-HH-NN.json pillanatképekből (a kampány kezdete óta halmozott számok)
#   A4-es, többoldalas PDF-et készít grafikonokkal és javaslatokkal → pdf/ÉÉÉÉ-HH-NN-ne-felj-hirdetes-jelentes.pdf
#   A „napi” számok az előző jelentés óta eltelt időre vonatkoznak (a két pillanatkép különbsége), így
#   a hirdetési fiók eltérő időzónája nem torzít. Az első napon a napi szám = a halmozott szám.
# Használat:  python3 jelentes.py [ÉÉÉÉ-HH-NN]      (alapértelmezés: a legfrissebb adatfájl)
# Frissítve: 2026-12-08 – a „ThruPlay jelentésenként” grafikon és a napszak külön oldalra került, a javaslatok saját oldalon
#   (az 1. oldal és a javaslatoldal kicsúszott a második naptól).
# Frissítve: 2027-01-01 – a kampány vége utáni (záró) jelentésben az eltelt idő aránya legfeljebb 100%, és a fejléc, valamint
#   a költségkeret-megjegyzés „lezárult”-at ír a „Hátralévő napok: 0” és a „103,4%” helyett.
# Frissítve: 2027-01-01 – csak az azonos kampányhoz (kampany_id) tartozó pillanatképeket hasonlítja össze, így a januári kampány
#   jelentései nulláról indulnak, és a decemberi számok nem torzítják a napi változást.
# Frissítve: 2027-01-01 – „elérés” mód a januári hajrához (a JSON-ban kampany.mod = "eleres"): saját cím (kampany.cim), az elérés,
#   a gyakoriság és a hivatkozáskattintás van elöl, külön oldal a két korosztálynak, és a költés üteme a kampány pontos
#   kezdetéhez és végéhez igazodik (kampany.kezdes_pontos, vege_pontos). A decemberi jelentések kimenete változatlan.
# Függőség:   python playwright + Chromium (a PDF nyomtatásához)

import json, sys, os, glob, html, datetime, asyncio

ALAP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADAT = os.path.join(ALAP, 'adatok')
PDF = os.path.join(ALAP, 'pdf')

MEGYE_HU = {
    'Alba': 'Fehér', 'Arad': 'Arad', 'Bihor': 'Bihar', 'Bistrița-Năsăud': 'Beszterce-Naszód', 'Brașov': 'Brassó',
    'Caraș-Severin': 'Krassó-Szörény', 'Cluj': 'Kolozs', 'Covasna': 'Kovászna', 'Harghita': 'Hargita',
    'Hunedoara': 'Hunyad', 'Maramureș': 'Máramaros', 'Mureș': 'Maros', 'Sălaj': 'Szilágy', 'Satu Mare': 'Szatmár',
    'Sibiu': 'Szeben', 'Timiș': 'Temes', 'Bacău': 'Bákó', 'Neamț': 'Neamț', 'Suceava': 'Suceava',
}
HONAP = ['január', 'február', 'március', 'április', 'május', 'június', 'július', 'augusztus', 'szeptember',
         'október', 'november', 'december']
NAP = ['hétfő', 'kedd', 'szerda', 'csütörtök', 'péntek', 'szombat', 'vasárnap']

C = {  # színek – a dataviz-palettából (validált), szöveg semleges tintával
    's1': '#257de0', 's2': '#f47230', 'track': '#e8eef0', 'grid': '#dfe5e3',
    'ink': '#1b2a25', 'ink2': '#5d6b66', 'brand': '#123c2f', 'brand2': '#1f7a3f', 'red': '#c8102e', 'amber': '#c98a00',
}

def hu_szam(x, tizedes=0):
    if x is None:
        return '–'
    s = f'{x:,.{tizedes}f}'.replace(',', ' ').replace('.', ',')
    return s.replace(' ', ' ')

def lej(x, tizedes=2):
    return hu_szam(x, tizedes) + ' lej'

def szazalek(a, b, tizedes=0):
    return '–' if not b else hu_szam(100 * a / b, tizedes) + '%'

def datum_hu(s):
    d = datetime.date.fromisoformat(s)
    return f'{d.year}. {HONAP[d.month - 1]} {d.day}. ({NAP[d.weekday()]})'

esc = html.escape

# ── SVG-grafikonok ────────────────────────────────────────────────────────────
def hbar(rows, w=640, label_w=170, row_h=24, color=C['s1'], fmt=lambda v: hu_szam(v), max_v=None, note=None):
    """rows: [(címke, érték, kiegészítő szöveg)] – vízszintes oszlopdiagram, egy sorozat"""
    max_v = max_v or max([r[1] for r in rows] + [1])
    bw = w - label_w - 120
    h = row_h * len(rows) + 8
    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img">']
    for i, (lab, v, extra) in enumerate(rows):
        y = 4 + i * row_h
        L = max(2, bw * v / max_v) if v else 0
        out.append(f'<text x="{label_w - 8}" y="{y + row_h / 2 + 4}" text-anchor="end" class="lab">{esc(lab)}</text>')
        out.append(f'<rect x="{label_w}" y="{y + 5}" width="{bw}" height="{row_h - 10}" rx="4" fill="{C["track"]}"/>')
        if L:
            out.append(f'<rect x="{label_w}" y="{y + 5}" width="{L:.1f}" height="{row_h - 10}" rx="4" fill="{color}"/>')
        txt = fmt(v) + (f'  <tspan class="sub">{esc(extra)}</tspan>' if extra else '')
        out.append(f'<text x="{label_w + L + 8:.1f}" y="{y + row_h / 2 + 4}" class="val">{txt}</text>')
    out.append('</svg>')
    return ''.join(out)

def grouped_hbar(groups, series, w=640, label_w=90, row_h=34, fmt=lambda v: hu_szam(v)):
    """groups: [(címke, [érték1, érték2])], series: [(név, szín)]"""
    max_v = max([max(v) for _, v in groups] + [1])
    bw = w - label_w - 70
    bar_h = (row_h - 10) / len(series)
    h = row_h * len(groups) + 30
    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img">']
    lx = label_w
    for name, col in series:  # jelmagyarázat
        out.append(f'<rect x="{lx}" y="4" width="12" height="12" rx="3" fill="{col}"/><text x="{lx + 18}" y="14" class="lab">{esc(name)}</text>')
        lx += 18 + 9 * len(name) + 24
    for i, (lab, vals) in enumerate(groups):
        y = 26 + i * row_h
        out.append(f'<text x="{label_w - 8}" y="{y + row_h / 2 + 2}" text-anchor="end" class="lab">{esc(lab)}</text>')
        for j, v in enumerate(vals):
            yy = y + 4 + j * bar_h
            L = max(2, bw * v / max_v) if v else 0
            if L:
                out.append(f'<rect x="{label_w}" y="{yy:.1f}" width="{L:.1f}" height="{bar_h - 2:.1f}" rx="3" fill="{series[j][1]}"/>')
            out.append(f'<text x="{label_w + L + 6:.1f}" y="{yy + bar_h - 4:.1f}" class="val sm">{fmt(v)}</text>')
    out.append('</svg>')
    return ''.join(out)

def vbar_hours(vals, w=640, h=190, color=C['s1']):
    """vals: 24 elemű lista (romániai óra 0–23)"""
    max_v = max(vals + [1])
    pl, pb, pt = 34, 26, 12
    cw = (w - pl - 8) / 24
    ph = h - pb - pt
    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img">']
    for k in range(0, 5):
        gv = max_v * k / 4
        y = pt + ph - ph * k / 4
        out.append(f'<line x1="{pl}" x2="{w - 8}" y1="{y:.1f}" y2="{y:.1f}" stroke="{C["grid"]}" stroke-width="1"/>')
        out.append(f'<text x="{pl - 6}" y="{y + 4:.1f}" text-anchor="end" class="ax">{hu_szam(gv)}</text>')
    for hr, v in enumerate(vals):
        x = pl + hr * cw
        if v:
            bh = ph * v / max_v
            out.append(f'<rect x="{x + 3:.1f}" y="{pt + ph - bh:.1f}" width="{cw - 6:.1f}" height="{bh:.1f}" rx="3" fill="{color}"/>')
        if hr % 2 == 0:
            out.append(f'<text x="{x + cw / 2:.1f}" y="{h - 8}" text-anchor="middle" class="ax">{hr}</text>')
    out.append('</svg>')
    return ''.join(out)

def progress(spent, budget, day_frac, w=640, h=58):
    p = min(1, spent / budget) if budget else 0
    bw = w - 2
    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img">',
           f'<rect x="1" y="10" width="{bw}" height="18" rx="9" fill="{C["track"]}"/>',
           f'<rect x="1" y="10" width="{max(4, bw * p):.1f}" height="18" rx="9" fill="{C["brand2"]}"/>']
    xi = 1 + bw * min(1, day_frac)
    out.append(f'<line x1="{xi:.1f}" x2="{xi:.1f}" y1="4" y2="34" stroke="{C["ink"]}" stroke-width="2" stroke-dasharray="3 3"/>')
    out.append(f'<text x="1" y="50" class="lab">Elköltve: {lej(spent)} ({szazalek(spent, budget, 1)})</text>')
    out.append(f'<text x="{w - 1}" y="50" text-anchor="end" class="lab">Szaggatott vonal: az eltelt idő aránya ({hu_szam(100 * day_frac, 1)}%)</text>')
    out.append('</svg>')
    return ''.join(out)

def line_cum(points, ideal, w=640, h=200, start=None):
    """points: [(dátum, halmozott költés)], ideal: [(dátum, ideális halmozott költés)] – egy tengely, két vonal"""
    allv = [v for _, v in points] + [v for _, v in ideal] + [1]
    max_v = max(allv) * 1.1
    pl, pb, pt, pr = 44, 26, 12, 12
    n = max(len(ideal), len(points), 2)
    ph, pw = h - pb - pt, w - pl - pr
    nap_ix = lambda dt, i: (datetime.date.fromisoformat(dt) - start).days if start else i
    if start:
        n = max([nap_ix(a, 0) for a, _ in points + ideal]) + 1
    X = lambda i: pl + pw * i / (n - 1)
    Y = lambda v: pt + ph - ph * v / max_v
    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img">']
    for k in range(5):
        gv = max_v * k / 4
        out.append(f'<line x1="{pl}" x2="{w - pr}" y1="{Y(gv):.1f}" y2="{Y(gv):.1f}" stroke="{C["grid"]}"/>')
        out.append(f'<text x="{pl - 6}" y="{Y(gv) + 4:.1f}" text-anchor="end" class="ax">{hu_szam(gv)}</text>')
    def path(pts, col, dash=''):
        d = ' '.join(f'{"M" if i == 0 else "L"}{X(nap_ix(a, i)):.1f},{Y(v):.1f}' for i, (a, v) in enumerate(pts))
        return f'<path d="{d}" fill="none" stroke="{col}" stroke-width="2" {dash} stroke-linejoin="round"/>'
    out.append(path(ideal, C['ink2'], 'stroke-dasharray="5 4"'))
    out.append(path(points, C['s1']))
    for i, (a, v) in enumerate(points):
        out.append(f'<circle cx="{X(nap_ix(a, i)):.1f}" cy="{Y(v):.1f}" r="4" fill="{C["s1"]}" stroke="#fff" stroke-width="2"/>')
    for i, (dt, _) in enumerate(ideal):
        if i % max(1, n // 8) == 0 or i == n - 1:
            out.append(f'<text x="{X(i):.1f}" y="{h - 8}" text-anchor="middle" class="ax">{dt[8:10]}.</text>')
    out.append('</svg>')
    return ''.join(out)

# ── adatok ───────────────────────────────────────────────────────────────────
def betolt(datum=None):
    files = sorted(glob.glob(os.path.join(ADAT, '*.json')))
    if not files:
        sys.exit('nincs adatfájl')
    snaps = [json.load(open(f, encoding='utf-8')) for f in files]
    if datum:
        snaps = [s for s in snaps if s['datum'] <= datum]
    kid = snaps[-1]['kampany'].get('kampany_id')
    snaps = [s for s in snaps if s['kampany'].get('kampany_id') == kid]
    return snaps[-1], (snaps[-2] if len(snaps) > 1 else None), snaps

ADDITIV = ['eleres', 'megjelenesek', 'koltes', 'lejatszasok', 'lejatszas_3mp', 'lejatszas_2mp_folyamatos', 'thruplay',
           'p25', 'p50', 'p75', 'p95', 'p100', 'oldalaktivitas', 'reakciok', 'hozzaszolasok', 'megosztasok', 'mentesek',
           'kattintasok_osszes', 'hivatkozas_kattintas']

def napi(d, p):
    o = d['osszesen']
    if not p:
        return dict(o)
    q = p['osszesen']
    r = {k: round(o.get(k, 0) - q.get(k, 0), 2) for k in ADDITIV}
    return r

# ── HTML ─────────────────────────────────────────────────────────────────────
CSS = r'''
@font-face { font-family: 'Pop'; src: url('file:///usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'); font-weight: 700; }
@font-face { font-family: 'Pop'; src: url('file:///usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf'); font-weight: 500; }
@font-face { font-family: 'Int'; src: url('file:///usr/share/fonts/opentype/inter/Inter-Regular.otf'); font-weight: 400; }
@font-face { font-family: 'Int'; src: url('file:///usr/share/fonts/opentype/inter/Inter-SemiBold.otf'); font-weight: 600; }
@page { size: A4; margin: 14mm 14mm 16mm 14mm; }
* { box-sizing: border-box; }
body { font-family: 'Int', 'Inter', 'Helvetica Neue', Arial, sans-serif; color: #1b2a25; font-size: 10.5pt; line-height: 1.45; margin: 0; background: #fff; }
h1, h2, h3 { font-family: 'Pop', 'Poppins', Arial, sans-serif; color: #123c2f; margin: 0; }
h1 { font-size: 21pt; line-height: 1.15; font-weight: 700; }
h2 { font-size: 13.5pt; margin: 18px 0 8px; font-weight: 700; }
h3 { font-size: 11pt; margin: 12px 0 4px; font-weight: 500; }
.band { background: #123c2f; color: #fff; border-radius: 12px; padding: 18px 22px 16px; position: relative; overflow: hidden; }
.band h1 { color: #fff; }
.band .meta { color: #cfe3da; font-size: 9.5pt; margin-top: 6px; }
.tri { position: absolute; left: 0; right: 0; bottom: 0; height: 5px; display: flex; }
.tri i { flex: 1; } .tri i:nth-child(1) { background: #c8102e; } .tri i:nth-child(2) { background: #fff; } .tri i:nth-child(3) { background: #1f7a3f; }
.kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-top: 14px; }
.kpi { border: 1px solid #dfe5e3; border-radius: 10px; padding: 9px 11px; }
.kpi .v { font-family: 'Pop', Arial, sans-serif; font-weight: 700; font-size: 17pt; color: #123c2f; line-height: 1.1; }
.kpi .l { font-size: 8.5pt; color: #5d6b66; }
.kpi .d { font-size: 8.5pt; color: #1f7a3f; font-weight: 600; }
.box { background: #f4f8f6; border-radius: 10px; padding: 11px 14px; }
.note { color: #5d6b66; font-size: 8.5pt; }
table { width: 100%; border-collapse: collapse; font-size: 9.5pt; }
th { text-align: left; color: #5d6b66; font-weight: 600; border-bottom: 1px solid #c9d3cf; padding: 4px 6px; }
td { border-bottom: 1px solid #edf1ef; padding: 4px 6px; }
td.n, th.n { text-align: right; font-variant-numeric: tabular-nums; }
.page { page-break-after: always; }
.page:last-child { page-break-after: auto; }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.rec { border-left: 4px solid #1f7a3f; padding: 4px 0 4px 12px; margin: 7px 0; break-inside: avoid; }
.rec b { font-family: 'Pop', Arial, sans-serif; font-weight: 500; color: #123c2f; }
svg text { font-family: 'Int', Arial, sans-serif; }
svg .lab { font-size: 11px; fill: #1b2a25; }
svg .val { font-size: 11px; fill: #1b2a25; font-weight: 600; }
svg .val.sm { font-size: 10px; }
svg .sub { font-size: 10px; fill: #5d6b66; font-weight: 400; }
svg .ax { font-size: 10px; fill: #5d6b66; }
.foot { margin-top: 18px; color: #5d6b66; font-size: 8pt; border-top: 1px solid #dfe5e3; padding-top: 6px; }
'''

def epit(d, p, snaps):
    k, o = d['kampany'], d['osszesen']
    n = napi(d, p)
    elso = p is None
    start = datetime.date.fromisoformat(k['kezdes']); vege = datetime.date.fromisoformat(k['vege'])
    ma = datetime.date.fromisoformat(d['datum'])
    ossz_nap = (vege - start).days + 1
    eltelt = min(ossz_nap, (ma - start).days + 1)
    hatra = max(0, (vege - ma).days)
    budget = k['koltsegkeret_lej']
    day_frac = min(1, ((ma - start).days + 0.85) / ossz_nap)  # a jelentés este 20 órakor készül
    lezarult = ma > vege
    eleres_mod = k.get('mod') == 'eleres'
    if k.get('kezdes_pontos'):
        kp, vp = (datetime.datetime.fromisoformat(k[x]) for x in ('kezdes_pontos', 'vege_pontos'))
        arany = lambda nap: max(0, min(1, (datetime.datetime.combine(nap, datetime.time(19, 35)) - kp) / (vp - kp)))
        day_frac = arany(ma)
    napi_cel = (budget - o['koltes']) / hatra if hatra else 0
    vh = k.get('video_hossz_mp', 0)

    def kpi(v, l, dlt=None):
        dd = f'<div class="d">{dlt}</div>' if dlt else ''
        return f'<div class="kpi"><div class="v">{v}</div><div class="l">{l}</div>{dd}</div>'
    def plus(x, f=hu_szam):
        return None if elso else f'+{f(x)} az előző jelentés óta'

    cpt = o['koltes'] / o['thruplay'] if o['thruplay'] else 0
    kpis = ''.join([
        kpi(hu_szam(o['eleres']), 'elért ember', plus(n['eleres'])),
        kpi(hu_szam(o['megjelenesek']), 'megjelenés', plus(n['megjelenesek'])),
        kpi(hu_szam(o['thruplay']), 'ThruPlay (≥ 15 mp nézés)', plus(n['thruplay'])),
        kpi(lej(o['koltes']), 'elköltve', plus(n['koltes'], lej)),
        kpi(lej(cpt, 3), 'egy ThruPlay ára'),
        kpi(lej(o['cpm']), 'CPM (1000 megjelenés)'),
        kpi(hu_szam(o['gyakorisag'], 2), 'gyakoriság (megjelenés/fő)'),
        kpi(szazalek(o['thruplay'], o['megjelenesek'], 1), 'ThruPlay-arány'),
    ])
    ezer = lambda x: lej(1000 * x['koltes'] / x['eleres']) if x.get('eleres') else '–'
    if eleres_mod:
        kpis = ''.join([
            kpi(hu_szam(o['eleres']), 'elért ember', plus(n['eleres'])),
            kpi(hu_szam(o['gyakorisag'], 2), 'gyakoriság (megjelenés/fő)'),
            kpi(hu_szam(o.get('hivatkozas_kattintas', 0)), 'kattintás a felhívásra', plus(n.get('hivatkozas_kattintas', 0))),
            kpi(lej(o['koltes']), 'elköltve', plus(n['koltes'], lej)),
            kpi(hu_szam(o['megjelenesek']), 'megjelenés', plus(n['megjelenesek'])),
            kpi(ezer(o), '1000 elért ember ára'),
            kpi(lej(o['cpm']), 'CPM (1000 megjelenés)'),
            kpi(hu_szam(o['thruplay']), 'ThruPlay (≥ 15 mp nézés)', plus(n['thruplay'])),
        ])

    # 1. oldal
    s = [f'<section class="page"><div class="band"><div class="note" style="color:#9fc7b6">MVMIA – Facebook-hirdetés napi jelentése</div>'
         f'<h1>{esc(k.get("cim", "„Ne félj!” – kiírásvideó"))}</h1><div class="meta">{datum_hu(d["datum"])} · rögzítve: {esc(d.get("rogzitve", ""))} · '
         f'{(f"a kampány lezárult ({ossz_nap} nap)" if lezarult else f"{eltelt}. nap a {ossz_nap}-ból")} · {esc(k["hirdetessorozat"])}</div><div class="tri"><i></i><i></i><i></i></div></div>',
         f'<div class="kpis">{kpis}</div>',
         f'<h2>A nap röviden</h2><div class="box">{esc(d.get("osszefoglalo", ""))}</div>',
         f'<h2>Költségkeret</h2>{progress(o["koltes"], budget, day_frac)}',
         f'<p class="note">Teljes keret: {lej(budget, 0)} ({esc(k.get("koltsegkeret_megjegyzes", ""))}), {k["kezdes"].replace("-", ".")}.–{k["vege"].replace("-", ".")}. '
         + (f'A kampány lezárult; a keretből {lej(budget - o["koltes"])} maradt el nem költve. ' if lezarult else f'Hátralévő napok: {hatra}; a maradék kerethez napi átlag kb. {lej(napi_cel)} tartozik. ') +
         f'Licit: {esc(k["licit"])}, cél: {esc(k["cel"])}.</p>']
    if len(snaps) > 1:
        pts = [(x['datum'], x['osszesen']['koltes']) for x in snaps if x['datum'] <= d['datum']]
        ideal = [((start + datetime.timedelta(days=i)).isoformat(), budget * (i + 1) / ossz_nap) for i in range(ossz_nap)]
        if k.get('kezdes_pontos'):
            pts = [(k['kezdes'], 0)] + [x for x in pts if x[0] > k['kezdes']]
            ideal = [(k['kezdes'], 0)] + [(a, budget * arany(datetime.date.fromisoformat(a))) for a, _ in ideal[1:]]
        s.append(f'<h3>Halmozott költés (kék) és az egyenletes ütem (szaggatott), lej</h3>{line_cum(pts, ideal, start=start if k.get("kezdes_pontos") else None)}')
        tp = []
        prev = None
        for x in snaps:
            if x['datum'] > d['datum']:
                break
            tp.append((x['datum'][5:].replace('-', '.') + '.', x['osszesen']['thruplay'] - (prev['osszesen']['thruplay'] if prev else 0)))
            prev = x
        tp_chart = f'<h2>ThruPlay jelentésenként</h2><p class="note">Az előző jelentés óta szerzett ThruPlay-megtekintések (az utolsó 12 jelentés).</p>{hbar([(a, b, None) for a, b in tp[-12:]], color=C["s1"])}'
    tp_chart = locals().get('tp_chart', '')
    off = d.get('fiok_ido_eltolas_ora', 0)
    hrs = [0] * 24
    for r in d.get('orak_fiokido', []):
        hrs[(r['ora'] + off) % 24] += r['megjelenesek']
    napszak = (f'<h2>Mikor látták? – megjelenések óránként (romániai idő)</h2>{vbar_hours(hrs, h=170)}'
               f'<p class="note">A hirdetési fiók időzónája {off} órával jár a romániai idő mögött; az órákat átszámoltuk romániai időre. A kampány kezdete óta halmozott adatok.</p>')
    if len(snaps) == 1:
        s.append(napszak)
    s.append('</section>')

    # januári hajrá: külön oldal a két korosztálynak
    if eleres_mod:
        s.append('<section class="page"><h2>A két korosztály</h2><table><tr><th>Mutató</th>' + ''.join(f'<th class="n">{esc(a["rovid"])}</th>' for a in d['hirdetessorozatok']) + '</tr>')
        elozo = {a['nev']: a for a in (p or {}).get('hirdetessorozatok', [])}
        for lab, fn in [('Elért ember', lambda a: hu_szam(a['eleres'])),
                        ('– az előző jelentés óta', lambda a: '–' if a['nev'] not in elozo else '+' + hu_szam(a['eleres'] - elozo[a['nev']]['eleres'])),
                        ('Megjelenés', lambda a: hu_szam(a['megjelenesek'])),
                        ('Gyakoriság (megjelenés/fő)', lambda a: hu_szam(a['megjelenesek'] / a['eleres'], 2) if a['eleres'] else '–'),
                        ('1000 elért ember ára', ezer),
                        ('Kattintás a felhívásra', lambda a: hu_szam(a.get('hivatkozas_kattintas', 0))),
                        ('ThruPlay (≥ 15 mp nézés)', lambda a: hu_szam(a.get('thruplay', 0))),
                        ('Elköltve / keret', lambda a: f'{lej(a["koltes"])} / {lej(a["koltsegkeret_lej"], 0)}'),
                        ('Állapot', lambda a: esc(a['allapot']))]:
            s.append(f'<tr><td>{lab}</td>' + ''.join(f'<td class="n">{fn(a)}</td>' for a in d['hirdetessorozatok']) + '</tr>')
        s.append('</table>')
        for a in d['hirdetessorozatok']:
            s.append(f'<h3>{esc(a["rovid"])} – a {lej(a["koltsegkeret_lej"], 0)}es keret</h3>{progress(a["koltes"], a["koltsegkeret_lej"], day_frac)}')
        if len(snaps) > 1:
            sor, prev = [], None
            for x in snaps:
                sor.append((x['datum'][5:].replace('-', '.') + '.', x['osszesen']['eleres'] - (prev['osszesen']['eleres'] if prev else 0), None)); prev = x
            s.append(f'<h2>Új elért emberek jelentésenként</h2>{hbar(sor[-13:], color=C["s1"])}')
        s.append('</section>')

    # 2. oldal – videó
    fun = [('Lejátszás elindult', o['lejatszasok'], None),
           ('3 mp-es lejátszás', o['lejatszas_3mp'], szazalek(o['lejatszas_3mp'], o['lejatszasok'])),
           ('2 mp folyamatosan', o['lejatszas_2mp_folyamatos'], szazalek(o['lejatszas_2mp_folyamatos'], o['lejatszasok'])),
           ('ThruPlay (15 mp)', o['thruplay'], szazalek(o['thruplay'], o['lejatszasok'])),
           (f'25% ({hu_szam(vh * .25)} mp)', o['p25'], szazalek(o['p25'], o['lejatszasok'])),
           (f'50% ({hu_szam(vh * .5)} mp)', o['p50'], szazalek(o['p50'], o['lejatszasok'])),
           (f'75% ({hu_szam(vh * .75)} mp)', o['p75'], szazalek(o['p75'], o['lejatszasok'])),
           (f'95% ({hu_szam(vh * .95)} mp)', o['p95'], szazalek(o['p95'], o['lejatszasok'])),
           (f'végig ({hu_szam(vh)} mp)', o['p100'], szazalek(o['p100'], o['lejatszasok']))]
    s.append(f'<section class="page"><h2>Meddig nézik a videót?</h2><p class="note">A kampány kezdete óta, a {hu_szam(vh, 1)} mp-es videó lejátszásai; a szürke szám a lejátszásokhoz viszonyított arány.</p>{hbar(fun, label_w=150)}')
    s.append('<h2>Aktivitás</h2><table><tr><th>Mutató</th><th class="n">Összesen</th>' + ('' if elso else '<th class="n">Az előző jelentés óta</th>') + '</tr>')
    for lab, key in [('Reakciók', 'reakciok'), ('Hozzászólások', 'hozzaszolasok'), ('Megosztások', 'megosztasok'), ('Mentések', 'mentesek'),
                     ('Kattintások (összes)', 'kattintasok_osszes'), ('Hivatkozáskattintások', 'hivatkozas_kattintas'), ('Oldalaktivitás', 'oldalaktivitas')]:
        s.append(f'<tr><td>{lab}</td><td class="n">{hu_szam(o.get(key, 0))}</td>' + ('' if elso else f'<td class="n">+{hu_szam(n.get(key, 0))}</td>') + '</tr>')
    s.append(f'</table><p class="note">CTR (összes kattintás / megjelenés): {hu_szam(o.get("ctr_osszes", 0), 2)}%. Az oldalaktivitás a Meta gyűjtőszáma (videómegtekintéseket is tartalmaz).</p>')
    el = d.get('elhelyezes', [])
    if el:
        s.append('<h2>Elhelyezések</h2><table><tr><th>Hol jelent meg</th><th class="n">Megjelenés</th><th class="n">ThruPlay</th><th class="n">ThruPlay-arány</th><th class="n">Végignézte</th><th class="n">Költés</th><th class="n">Egy ThruPlay</th></tr>')
        for e in el:
            s.append(f'<tr><td>{esc(e["nev"])}</td><td class="n">{hu_szam(e["megjelenesek"])}</td><td class="n">{hu_szam(e["thruplay"])}</td>'
                     f'<td class="n">{szazalek(e["thruplay"], e["megjelenesek"], 1)}</td><td class="n">{szazalek(e.get("p100", 0), e["megjelenesek"], 1)}</td>'
                     f'<td class="n">{lej(e["koltes"])}</td><td class="n">{lej(e["koltes"] / e["thruplay"], 3) if e["thruplay"] else "–"}</td></tr>')
        s.append('</table>')
    s.append('</section>')

    # 3. oldal – közönség
    kn = d.get('kor_nem', [])
    korok = []
    for r in kn:
        if r['kor'] not in korok:
            korok.append(r['kor'])
    groups = [(kor, [sum(r['megjelenesek'] for r in kn if r['kor'] == kor and r['nem'] == nem) for nem in ('Nő', 'Férfi')]) for kor in korok]
    tot_m = sum(r['megjelenesek'] for r in kn) or 1
    s.append(f'<section class="page"><h2>Kik látták? – életkor és nem (megjelenések)</h2>{grouped_hbar(groups, [("Nő", C["s1"]), ("Férfi", C["s2"])])}')
    s.append('<table><tr><th>Korcsoport</th><th class="n">Megjelenés</th><th class="n">Arány</th><th class="n">ThruPlay</th><th class="n">ThruPlay-arány</th><th class="n">Költés</th></tr>')
    for kor in korok:
        m = sum(r['megjelenesek'] for r in kn if r['kor'] == kor); t = sum(r['thruplay'] for r in kn if r['kor'] == kor)
        kc = sum(r['koltes'] for r in kn if r['kor'] == kor)
        s.append(f'<tr><td>{kor}</td><td class="n">{hu_szam(m)}</td><td class="n">{szazalek(m, tot_m, 1)}</td><td class="n">{hu_szam(t)}</td><td class="n">{szazalek(t, m, 1)}</td><td class="n">{lej(kc)}</td></tr>')
    s.append('</table>')
    mg = sorted(d.get('megyek', []), key=lambda r: -r['eleres'])
    tot_e = sum(r['eleres'] for r in mg) or 1
    s.append(f'<h2>Hol látták? – megyénként (elért emberek)</h2>{hbar([(MEGYE_HU.get(r["nev"], r["nev"]), r["eleres"], szazalek(r["eleres"], tot_e) + " · " + lej(r["koltes"])) for r in mg], label_w=130, row_h=21)}')
    s.append('<p class="note">A megyénkénti elérés összege kissé nagyobb lehet az összesítettnél, mert aki több megyében is járt, mindegyikben számít.</p></section>')

    # 4. oldal – (napszak) + javaslatok
    if len(snaps) > 1:
        s.append('<section class="page">' + ('' if eleres_mod else tp_chart) + napszak + ('' if eleres_mod else '</section>'))
    if not (eleres_mod and len(snaps) > 1):
        s.append('<section class="page">')
    s.append('<h2>Javaslatok</h2>')
    for j in d.get('javaslatok', []):
        s.append(f'<div class="rec"><b>{esc(j["cim"])}</b><br>{esc(j["szoveg"])}</div>')
    s.append(f'<div class="foot">Forrás: Meta Hirdetéskezelő, {esc(k["fiok_id"])} hirdetési fiók, {esc(k["kampany_id"])} kampány. '
             'A számok a kampány kezdete óta halmozottak; az „előző jelentés óta” értékek két jelentés különbségei. '
             'Készítette: Claude az MVMIA megbízásából · a kampány beállításain a jelentés semmit nem módosít.</div></section>')
    return f'<!doctype html><html lang="hu"><head><meta charset="utf-8"><title>Ne félj! hirdetés – {d["datum"]}</title><style>{CSS}</style></head><body>{"".join(s)}</body></html>'

async def nyomtat(html_str, pdf_path):
    from playwright.async_api import async_playwright
    tmp = pdf_path.replace('.pdf', '.html')
    open(tmp, 'w', encoding='utf-8').write(html_str)
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=['--allow-file-access-from-files'])
        pg = await b.new_page()
        await pg.goto('file://' + tmp)
        await pg.evaluate('document.fonts.ready')
        await pg.pdf(path=pdf_path, format='A4', print_background=True, prefer_css_page_size=True,
                     display_header_footer=True, header_template='<span></span>',
                     footer_template='<div style="font-size:7pt;color:#8a9692;width:100%;text-align:center;font-family:Arial">MVMIA – „Ne félj!” hirdetés · <span class="pageNumber"></span>/<span class="totalPages"></span></div>',
                     margin={'top': '14mm', 'bottom': '16mm', 'left': '14mm', 'right': '14mm'})
        await b.close()
    os.remove(tmp)

if __name__ == '__main__':
    d, p, snaps = betolt(sys.argv[1] if len(sys.argv) > 1 else None)
    os.makedirs(PDF, exist_ok=True)
    out = os.path.join(PDF, f'{d["datum"]}-ne-felj-hirdetes-jelentes.pdf')
    asyncio.run(nyomtat(epit(d, p, snaps), out))
    print(out)
