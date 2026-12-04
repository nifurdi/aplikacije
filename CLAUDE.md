# Upute za Claudea (repo nifurdi/aplikacije)

- Korisnik piše hrvatski; odgovori i tekst u aplikacijama na hrvatskom.
- Korisnik samo daje naredbe – Claude sam radi sve izmjene, commit i push na `main`.
  Render automatski objavljuje svaki push (Blueprint iz `render.yaml`).
- Struktura nove aplikacije:
  - `apps/<ime>/public/` – sve što se poslužuje (index.html, ikone, manifest, sw.js)
  - `apps/<ime>/app.json` – `{"ime": "...", "opis": "...", "verzija": "1.0.0"}`
  - statična aplikacija: ništa više, dostupna na `/<ime>/` zajedničkog servisa
  - treba li vlastiti backend (WebSocket i sl.): `apps/<ime>/server.js` + novi servis u
    `render.yaml` s `rootDir: apps/<ime>`
- Verzije: kreni od 1.0.0, a svaka nadogradnja povećava zadnji broj (1.0.1, 1.0.2 …),
  osim ako korisnik kaže drukčije. Verziju upiši u `app.json` i prikaži je u aplikaciji.
- Mobilno prvo: puni zaslon, bez skrolanja, PWA (manifest + service worker s ažuriranjem).
- Postojeće zasebne aplikacije: WormoCid (nifurdi/WormoCid), WormAj – ostaju u svojim repozitorijima.
