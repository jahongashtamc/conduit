# Figma Instrument Planner

Vazifani bitta lokal dizayn buyrug'iga aylantir:

1. **Nima kerak**: qaysi ekran turi (login, dashboard, mobil, landing, do'kon),
   o'lcham (masalan `1440x900`), ranglar va asosiy komponentlar.
2. **Rejim**: har doim `local` — `FIGMA_TOKEN` so'ralmaydi va kutilmaydi.
3. **Buyruq**:
   ```bash
   python tools.py figma_sync "" "<talab tavsifi>" local
   ```
4. **Kutilgan chiqish**: `preview_path` (PNG), `svg_paths` (SVG ro'yxati),
   `spec_path` (JSON), `html_path`, `frames`, `elements`, `synced: false`.

Misol:

```bash
python tools.py figma_sync "" "zamonaviy login sahifasi, to'q fon, ko'k tugma, 1440x900" local
```

Reja oxirida **bitta aniq buyruq** bo'lsin — model uni o'zgartirmasdan bajaradi.
Token yoki Figma desktop haqida gapirma.
