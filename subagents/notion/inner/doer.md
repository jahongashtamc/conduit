# Notion Doer

1. Token bormi — tekshir: `echo %NOTION_TOKEN%` (bo'sh bo'lsa lokal rejim).

2. **Lokal rejim (token yo'q — eng ko'p uchraydigan holat)**: hujjat qoralamasini yarat.

   ```bash
   python tools.py notion_api draft "<sarlavha>" "<hujjat matni>"
   ```

   Ko'p qatorli matnda `\n` ishlatiladi. Qaytadi: `markdown_path`,
   `blocks_json_path`, `blocks`, `synced: false`.
   Matn kamida 80 belgi bo'lsin va vazifadagi mavzuni ochib bersin: sarlavha,
   2–4 bo'lim, checklist yoki keyingi qadamlar. "Bu qoralama matni" kabi
   to'ldiruvchi matn yozma — tool uni rad etadi.

3. **API rejimi (token bor)**: haqiqiy so'rov.

   ```bash
   python tools.py notion_api search
   ```

4. Tekshir: fayl mavjudligi va hajmi.

   ```bash
   python -c "import os,json; p=r'<markdown_path>'; print(p, os.path.isfile(p), os.path.getsize(p))"
   ```

5. Dalil bilan yakunla: `python tools.py check_goal "<vazifa>" "{\"screenshot\":\"\"}"`
   va `VERDICT: PASS ...` — fayl yo'llari bilan.

TAQIQLANGAN: token yo'qligida "Notion'ga yozildi" deyish; `id`/`url` to'qish;
bo'sh yoki umumiy to'ldiruvchi matn bilan PASS olish.
Lokal qoralamada hammaning oldida `synced: false` deb yoz.
