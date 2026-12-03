# Designer Doer

1. Lokal dizayn yarat:

   ```bash
   python tools.py figma_sync "" "<talab tavsifi>" local
   ```

2. JSON'dan tekshir: `success`, `preview_ok`, `synced` (false), `frames`,
   `elements`, `svg_paths`, `preview_path`, `spec_path`, `html_path`.

3. Preview PNG'ni `backend/static/screenshots/designer_preview.png` ga va
   `latest.png` ga nusxala.

4. Fayllarni haqiqatan tekshir:

   ```bash
   python -c "import os; p=r'<preview>'; print(os.path.isfile(p), os.path.getsize(p) if os.path.isfile(p) else 0)"
   ```

5. `check_goal` ga `preview` va `spec` dalillarini ber.

6. Yakun: `VERDICT: PASS <preview> <hajm> <frames/elementlar> synced:false`.

TAQIQLANGAN: previewsiz PASS, "Figma'ga yuklandi" deyish, eski artefaktni
dalil qilish, token yo'qligini sabab qilib ishni to'xtatish.
