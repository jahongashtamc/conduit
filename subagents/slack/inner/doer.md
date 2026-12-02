# Slack Doer

1. Token bormi — tekshir: `echo %SLACK_BOT_TOKEN%` (bo'sh bo'lsa lokal rejim).

2. **Lokal rejim (token yo'q)**: yuborilmagan xabar qoralamasini yarat.

   ```bash
   python tools.py slack_api draft "#kanal" "<xabar matni>"
   ```

   Qaytadi: `payload_path` (JSON), `preview_path` (MD), `channel`, `synced: false`.

3. **API rejimi (token bor)**: haqiqiy yuborish.

   ```bash
   python tools.py slack_api post "#kanal" "<xabar matni>"
   ```

4. Tekshir: `payload_path` fayli mavjud va hajmi > 50 bayt.

5. Dalil bilan yakunla: `VERDICT: PASS ...` — fayl yo'li va `synced` holati bilan.

TAQIQLANGAN: qoralama yaratib "yuborildi" deyish; `ts` to'qish.
