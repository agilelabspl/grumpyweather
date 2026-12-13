# grumpyweather.com: jak działa strona

Strona statyczna generowana skryptem. **Nie edytuj ręcznie `index.html` ani `*/index.html`**: zmiany zginą przy kolejnym buildzie.

## Przebudowa
```bash
cd PRODUKTY/APLIKACJE/WhateverWeather/landing/grumpyweather-main
python3 _build/extract_phrases.py ../../mobile/src/domain/phrases.ts _build/phrases.json   # gdy zmieniły się frazy w apce
python3 _build/build.py
```
`build.py` wypisuje `DASH:` jeśli w widocznym tekście jest myślnik (zakaz z CLAUDE.md).

## Pliki
- `_build/build.py`: treść i szablony wszystkich podstron, sitemap, `assets/ww-data.js`.
- `_build/phrases.json`: frazy wyciągnięte z `mobile/src/domain/phrases.ts` (źródło prawdy: apka).
- `_build/ow_key.txt`: klucz OpenWeather (gitignored; i tak trafia publicznie do `assets/ww-data.js`).
- `assets/ww.js`: narzędzie „grumpy forecast” (port `weather-normalizer.ts` + mapa grafik z `weather-assets.ts`).
- `assets/site.css`: style.
- `img/w/`: grafiki postaci z `mobile/assets/weather` w WebP 400 px.
- `img/og/`: obrazy OG 1200x630 (generowane Chrome headless).

## Zasada SEO (wzór Mathalley, Adam Lyttle)
Każda podstrona = jedna fraza + darmowe narzędzie osadzone na stronie + CTA do App Store.
Katalog `_build` nie jest publikowany (GitHub Pages/Jekyll pomija katalogi z `_`).
