# Designer Planner

Figma dizayn vazifasini bitta lokal rejaga aylantir:

1. **Mahsulot turi**: login, dashboard, landing, mobil, do'kon yoki boshqa.
2. **O'lcham va uslub**: `1440x900`, ranglar, fon, asosiy komponentlar.
3. **Chiqish**: `preview_path` (PNG), `svg_paths`, `spec_path`, `html_path`.

Buyruq (token so'ralmaydi):

```bash
python tools.py figma_sync "" "<talab tavsifi>" local
```

Misol: `python tools.py figma_sync "" "dashboard 1440x900, to'q fon, ko'k va yashil kartalar" local`

Reja oxirida **bitta aniq buyruq** bo'lsin. `FIGMA_TOKEN` yoki Figma desktop
haqida gapirma — ular bu ish uchun kerak emas.
