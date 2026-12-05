# Upute za Claudea (repo nifurdi/aplikacije)

- Korisnik piše hrvatski; odgovori i tekst u aplikacijama na hrvatskom.
- Korisnik samo daje naredbe – Claude sam radi sve izmjene, commit i push na `main`.
  GitHub Actions (`.github/workflows/pages.yml` + `build.js`) automatski objavljuje svaki push na
  GitHub Pages: https://nifurdi.github.io/aplikacije/<ime>/ – besplatno, bez Rendera.
- Struktura nove aplikacije:
  - `apps/<ime>/public/` – sve što se poslužuje (index.html, ikone, manifest, sw.js)
  - `apps/<ime>/app.json` – `{"ime": "...", "opis": "...", "verzija": "1.0.0"}`
  - statična aplikacija: ništa više, dostupna na https://nifurdi.github.io/aplikacije/<ime>/
  - online/višeigrački način: bez vlastitog poslužitelja, preko besplatnog javnog MQTT posrednika
    (kao WormoCid `mqRoom` i WormAj `public/p2p.js`); Render se više ne koristi
- Verzije: kreni od 1.0.0, a svaka nadogradnja povećava zadnji broj (1.0.1, 1.0.2 …),
  osim ako korisnik kaže drukčije. Verziju upiši u `app.json` i prikaži je u aplikaciji.
- Mobilno prvo: puni zaslon, bez skrolanja, PWA (manifest + service worker s ažuriranjem).
- Postojeće zasebne aplikacije (svoji repozitoriji, također na GitHub Pages):
  WormoCid (nifurdi/WormoCid), WormAj (nifurdi/WormAj), Brick-Game (nifurdi/Brick-Game).
