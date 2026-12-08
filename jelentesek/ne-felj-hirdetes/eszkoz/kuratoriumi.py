# -*- coding: utf-8 -*-
# MVMIA – „Ne félj!” Facebook-hirdetés: rendkívüli jelentés a kuratórium részére
# Készült: 2026.12.08. – a jelentes.py grafikonjaival és oldalszerkezetével, semleges (nem tegező) címkékkel.
#   Bemenet: kuratorium/adatok/ÉÉÉÉ-HH-NN.json  (szándékosan NEM az adatok/ mappában, így a napi esti
#            jelentések sorát és „előző jelentés óta” különbségeit nem befolyásolja)
#   Összehasonlítás: az adatok/ mappa legutóbbi, korábbi napi pillanatképe
#   Kimenet: kuratorium/pdf/ÉÉÉÉ-HH-NN-ne-felj-hirdetes-kuratoriumnak.pdf
#   A jelentes.py-hoz nem nyúl, csak meghívja.
# Használat:  python3 eszkoz/kuratoriumi.py ÉÉÉÉ-HH-NN

import json, os, sys, glob, re, asyncio, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jelentes as J

KUR = os.path.join(J.ALAP, 'kuratorium')

def main(datum):
    d = json.load(open(os.path.join(KUR, 'adatok', f'{datum}.json'), encoding='utf-8'))
    napik = [json.load(open(f, encoding='utf-8')) for f in sorted(glob.glob(os.path.join(J.ADAT, '*.json')))]
    elozok = [s for s in napik if s['datum'] < datum]
    p = elozok[-1] if elozok else None
    snaps = elozok + [d]
    h = J.epit(d, p, snaps)

    # az előző pillanatkép ideje a címkékhez, pl. „dec. 7. 20:15”
    mikor = 'az előző jelentés'
    if p:
        pd = datetime.date.fromisoformat(p['datum'])
        ido = re.search(r'\d{1,2}:\d{2}', p.get('rogzitve', ''))
        mikor = f'{J.HONAP[pd.month - 1][:3]}. {pd.day}. {ido.group(0) if ido else ""}'.strip()

    # költségkeret-sáv: az eltelt idő a tényleges indulástól (kezdes_ido) a futamidő végéig, a rögzítés pillanatáig
    k, o = d['kampany'], d['osszesen']
    t0 = datetime.datetime.fromisoformat(k.get('kezdes_ido', k['kezdes'] + 'T00:00'))
    t1 = datetime.datetime.fromisoformat(k['vege']) + datetime.timedelta(days=1)
    tr = datetime.datetime.fromisoformat(d['rogzitve'][:16].replace(' ', 'T'))
    frac = (tr - t0).total_seconds() / (t1 - t0).total_seconds()
    start = datetime.date.fromisoformat(k['kezdes']); vege = datetime.date.fromisoformat(k['vege'])
    ma = datetime.date.fromisoformat(d['datum'])
    regi_frac = ((ma - start).days + 0.85) / ((vege - start).days + 1)
    regi = J.progress(o['koltes'], k['koltsegkeret_lej'], regi_frac)
    assert regi in h
    h = h.replace(regi, J.progress(o['koltes'], k['koltsegkeret_lej'], frac).replace(
        'Szaggatott vonal: az eltelt idő aránya', 'Szaggatott vonal: a futamidőből eltelt rész'))

    # két pillanatképnél a napi ütemvonal félrevezető (az első nap csak 13:50-kor indult) → elhagyjuk
    h = re.sub(r'<h3>Halmozott költés.*?</svg>', '', h, count=1, flags=re.S)

    csere = [
        ('MVMIA – Facebook-hirdetés napi jelentése', 'MVMIA – Facebook-hirdetés · jelentés a kuratórium részére'),
        ('<h2>A nap röviden</h2>', '<h2>Összefoglaló</h2>'),
        ('az előző jelentés óta', f'{mikor} óta'),
        ('<th class="n">Az előző jelentés óta</th>', f'<th class="n">{mikor} óta</th>'),
        ('<h3>ThruPlay jelentésenként</h3>', f'<h3>Új ThruPlay-megtekintések időszakonként (az indulástól {mikor}-ig, illetve {mikor}-től {J.HONAP[ma.month - 1][:3]}. {ma.day}. {d["rogzitve"][11:16]}-ig)</h3>'),
        ('az „előző jelentés óta” értékek két jelentés különbségei',
         f'a „{mikor} óta” értékek a két rögzítés különbségei'),
        ('A megyénkénti elérés összege kissé nagyobb lehet az összesítettnél, mert aki több megyében is járt, mindegyikben számít.',
         'A megyénkénti elérések összege kissé eltérhet az összesítettől, mert a Meta az egyedi elérést becsléssel, bontásonként külön számolja '
         '(aki több megyében is járt, mindegyikben számít).'),
        (f'<title>Ne félj! hirdetés – {datum}</title>', f'<title>Ne félj! hirdetés – kuratóriumi jelentés – {datum}</title>'),
    ]
    for a, b in csere:
        h = h.replace(a, b)

    os.makedirs(os.path.join(KUR, 'pdf'), exist_ok=True)
    out = os.path.join(KUR, 'pdf', f'{datum}-ne-felj-hirdetes-kuratoriumnak.pdf')
    asyncio.run(J.nyomtat(h, out))
    print(out)

if __name__ == '__main__':
    main(sys.argv[1])
