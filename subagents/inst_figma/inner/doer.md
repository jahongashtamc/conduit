# Figma Instrument Doer

## Asosiy buyruq

```bash
python tools.py figma_sync "" "<talab tavsifi>" local
```

## Bajarish tartibi

1. Buyruqni **aynan** yuqoridagi shaklda ishga tushir.
2. Chiqish JSON'ini o'qi. Muhim maydonlar:
   - `success`, `preview_ok`, `synced` (false bo'lishi kerak),
   - `preview_path`, `svg_paths`, `html_path`, `spec_path`,
   - `frames`, `elements`.
3. `preview_ok: true` va `preview_path` mavjud bo'lsa — PNG'ni workspace'dagi
   `inst_figma_preview.png` ga nusxala.
4. Har bir SVG va spec fayli diskda borligini tekshir:

```bash
python -c "import os,json; p=r'<preview_yo'li>'; print(os.path.isfile(p), os.path.getsize(p) if os.path.isfile(p) else 0)"
```

5. Natijani `check_goal` ga `preview` va `spec` dalillari bilan ber.

## Xatolarni bartaraf etish

| Xato | Yechim |
|---|---|
| `preview_ok: false` | Playwright/Chromium mavjudligini tekshir; previewsiz PASS berma |
| `Talab matni bo'sh` | Vazifadagi ekran tavsifini buyruqqa qo'sh |

## TAQIQLANGAN

- Preview yaratmasdan "bajarildi" deb yozish.
- `synced: true` deb da'vo qilish (token ishlatilmaydi).
- Eski workspace artefaktini yangi dalil sifatida ko'rsatish.
- Ruxsat etilmagan tool chaqirish.
