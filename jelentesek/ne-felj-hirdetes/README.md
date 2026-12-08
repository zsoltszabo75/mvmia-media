# „Ne félj!” Facebook-hirdetés – napi jelentések

Készült: 2026.12.07. – az MVMIA „Ne félj!” novellapályázatának kiírásvideó-hirdetéséről minden este
(romániai idő szerint kb. 20:00-kor) részletes PDF-jelentés készül grafikonokkal és javaslatokkal.
Frissítve: 2026.12.08. – új `kuratorium/` mappa a rendkívüli, kuratóriumi jelentéseknek (a napi sort nem érinti).

- Kampány: **Ne félj! – kiírásvideó – 2026. december** (id 52846225817254), hirdetési fiók 1411904215722451
- Hirdetéssorozat: Erdély, 15 megye – magyar nyelv – 18+ · cél: ThruPlay · teljes keret 247 lej (≈ 300 lej áfával)
- Futás: 2026.12.07. – 2026.12.31. (januárban rövid emlékeztető kör a jan. 15-i határidő előtt, külön kerettel)

## Mappák

| Mappa | Tartalom |
|---|---|
| `adatok/ÉÉÉÉ-HH-NN.json` | az aznapi pillanatkép: a kampány **kezdete óta halmozott** számok + bontások + összefoglaló és javaslatok |
| `pdf/ÉÉÉÉ-HH-NN-ne-felj-hirdetes-jelentes.pdf` | a kész jelentés |
| `eszkoz/jelentes.py` | a jelentéskészítő (JSON → grafikonok → A4-es PDF) |

A „napi” számok az előző jelentés óta eltelt időre vonatkoznak (két pillanatkép különbsége), így a hirdetési
fiók időzónája (10 órával a romániai idő mögött) nem torzít.

## Így készül egy jelentés

1. **Adatgyűjtés** a beépített böngészőben, a Meta Hirdetéskezelőben (csak olvasás, a kampányon semmit nem módosítunk).
   A dátumtartomány a kampány teljes ideje: `…/adsmanager/manage/campaigns?act=1411904215722451&date=2026-12-06_<holnap>`.
   - Oszlopok „Videóhoz kötődő aktivitás”: megjelenés, elérés, költés, lejátszások, 3 mp, 2 mp folyamatos, ThruPlay, 25/50/75/95/100%
   - Oszlopok „Interakció”: reakciók, hozzászólások, megosztások, mentések, oldalaktivitás
   - Oszlopok „Megjelenés”: gyakoriság, CPM · „Teljesítmény és kattintások”: összes kattintás, CTR
   - Bontások (egyenként, utána a „Bontás” menüben a chip ×-ével eltávolítva): **Régió**, **Életkor és nem**,
     **Elhelyezés**, **Napszak (hirdetési fiók helye szerinti időzóna)**
   - Hirdetéssorozatok fül: költségkeret, ütemezés
   - A végén az oszlopokat vissza „Teljesítmény”-re, bontás nélkül.
2. **Adatfájl**: `adatok/ÉÉÉÉ-HH-NN.json` az előző napi fájl szerkezetével (halmozott számok!), magyar nyelvű
   `osszefoglalo` (3–4 mondat, tegező, a változásokra fókuszálva) és 4–6 `javaslatok` elem (cím + szöveg),
   az előző napokhoz képesti trendekkel. A javaslatok csak javaslatok: a kampányon semmit nem módosítunk.
3. **PDF**: `python3 eszkoz/jelentes.py` (Python Playwright + Chromium kell hozzá).
4. Commit + push a `main` ágra, majd rövid üzenet Zsoltinak a legfontosabb számokkal és a PDF-fel;
   emlékeztetni kell, hogy a GitHub Desktopban pulloljon.

## Rendkívüli (kuratóriumi) jelentés

A `kuratorium/` mappában vannak a kérésre, napközben készült jelentések (lásd `kuratorium/README.md`).
A napi esti jelentés ezeket **nem** használja és nem módosítja: az adatfájl csak az `adatok/` mappából olvas.
