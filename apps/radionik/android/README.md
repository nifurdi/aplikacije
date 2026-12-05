# RadioNik – Android (APK)

APK se slaže bez Android SDK-a: `app.py` je nativni kod (Activity + WebView, servis s MediaSessionom,
obavijest s kontrolama, samoažuriranje), `dexasm.py` ga prevodi u `classes.dex`, `build.py` slaže
manifest, resurse i ZIP, `verify.py` provjerava dex kod, `sign.py` potpisuje (APK Signature Scheme v2).

Nova verzija (npr. 1.3):
1. promijeni `../public/index.html` i/ili `app.py`
2. `RN_VERSION=1.3 python3 build.py RadioNik-unsigned.apk && python3 verify.py`
3. `python3 sign.py RadioNik-unsigned.apk ../public/RadioNik-1.3.apk <keystore.p12> <lozinka>` i kopija u `../public/RadioNik.apk`
4. u `../public/version.json` upiši `"verzija": "1.3"`, `"code": 203` (code = 100 + glavni*100 + sporedni) i novi `apk`
5. commit + push – aplikacija na mobitelu sama skida novu verziju pri sljedećem pokretanju

Potpisni ključ NIJE u repozitoriju. Ažuriranje mora biti potpisano istim ključem kao instalirana aplikacija.
