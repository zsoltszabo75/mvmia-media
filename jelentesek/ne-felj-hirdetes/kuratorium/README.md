# Rendkívüli jelentések a kuratórium részére

Készült: 2026.12.08. – a „Ne félj!” hirdetésről, a napi esti jelentésektől függetlenül, kérésre készült jelentések.

- `adatok/ÉÉÉÉ-HH-NN.json` – a pillanatkép (ugyanaz a szerkezet, mint a napi adatfájloké, semleges, nem tegező szöveggel;
  a `kampany.kezdes_ido` a hirdetés tényleges indulása, ehhez mérjük a költés ütemét)
- `pdf/ÉÉÉÉ-HH-NN-ne-felj-hirdetes-kuratoriumnak.pdf` – a kész jelentés
- Készítő: `python3 eszkoz/kuratoriumi.py ÉÉÉÉ-HH-NN` (a `jelentes.py` grafikonjait használja, azt nem módosítja)

Ezek a fájlok szándékosan nincsenek az `adatok/` mappában: így a napi esti jelentések „előző jelentés óta”
különbségeit és grafikonjait nem befolyásolják. Az összehasonlítás alapja mindig a legutóbbi korábbi napi esti pillanatkép.
