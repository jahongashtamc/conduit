# Designer Doer

1. Token bormi — tekshir: `echo %FIGMA_TOKEN%` (bo'sh bo'lsa lokal rejim).

2. **Lokal rejim (token yo'q)**: dizayn spec yarat.

   ```bash
   python tools.py figma_sync "" "<talab tavsifi>" local
   ```

   Misol: `figma_sync "" "Login sahifasi 1440x900, ko'k va oq ranglar, 2 karta" local`

   Qaytadi: `spec_path` (JSON), `frames`, `tokens`, `synced: false`.
   JSON ichida: `frames[].elements[]` (type/x/y/width/height/fill),
   `tokens.colors/spacing/radius/typography`.

3. **API rejimi (token + file key bor)**:

   ```bash
   python tools.py figma_sync "<file_key>" "<talab>"
   ```

4. Tekshir: `spec_path` mavjud, hajmi > 200 bayt, `frames >= 1`, `tokens >= 3`.

5. Dalil bilan yakunla: `VERDICT: PASS ...` — `spec_path` va `synced` holati bilan.

TAQIQLANGAN: token yo'qligida "Figma'ga yuklandi" deyish; soxta frame/token yozish.
