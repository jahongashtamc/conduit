# Editor Doer

Bajarish qadamlari:

1. Ishchi papkada `tools.py` bor. Montaj buyrug'i:

   ```bash
   python tools.py video_render "<klip1>" ["<klip2>" ...] --out "<natija.mp4>" <davomiylik_soniya>
   ```

   - Klip yo'llari **qo'shtirnoq ichida** — probel va kirill harflar uchun shart.
   - `--out` berilmasa natija `workspaces/editor/montage.mp4` ga tushadi.
   - Davomiylik — har bir klippan olinadigan sekund (masalan `2.0`). `0` bersangiz
     butun klip ishlatiladi.
   - Audio: oxirgi argument sifatida audio fayl yo'li (`music.mp3`) — u klip
     ovozlarini butunlay almashtiradi. Klip ovozi ustiga musiqa qo'shish uchun
     `--music "<musiqa.mp3>" --music-volume 0.3` ishlatiladi (klip ovozi
     chiqqanda musiqa avtomatik pasayadi).
   - Klip orasiga o'tish: `--transition fade` (yoki `dissolve`, `wipeleft`,
     `slideup`) va `--transition-seconds 0.5`. O'tish davomiyligi eng qisqa
     klipning yarmidan oshmaydi va yakuniy videoni shuncha qisqartiradi.

2. Chiqish JSON'ini o'qi:
   - `success: true` → `video_path`, `inputs`, `frames`, `fps`, `width`, `height`,
     `transition`, `music`, `clips`, `validation` maydonlari.
   - `success: false` → `error` maydonidagi sababni o'qi va tuzat.
     Eng ko'p uchraydigan sabab: kirish fayli topilmadi (yo'l xato yozilgan)
     yoki `validation.issues` (o'lcham/davomiylik/ovoz kutilganidek emas).

3. **Klip mavjudligini oldindan tekshir** (montajdan oldin, vaqtni tejaydi):

   ```bash
   python -c "import os,sys; [print(p, os.path.isfile(p), os.path.getsize(p) if os.path.isfile(p) else 0) for p in sys.argv[1:]]" "klip1.mp4" "klip2.mp4"
   ```

4. `frames > 0` va `bytes > 0` bo'lishi shart — aks holda video buzuq.

5. Natijani tekshir (ffprobe bilan haqiqiy davomiylik):

   ```bash
   ffprobe -v error -show_entries format=duration -of csv=p=0 "<video_path>"
   ```

   Montaj JSON'idagi `validation` allaqachon o'lcham, davomiylik va ovoz
   oqimini o'z ichiga oladi — `validation.valid: true` bo'lsa qo'shimcha
   tekshiruv shart emas, lekin `duration` kutilgan qiymatga mos bo'lsin.

TAQIQLANGAN: klip yo'qligida soxta video yaratishga urinish; `video_path` ni
o'zingdan to'qib yozish; faylni tekshirmasdan "tayyor" deyish.

## Muammolarni bartaraf etish

| Xato | Sabab | Yechim |
|---|---|---|
| `Haqiqiy montaj uchun kamida bitta mavjud kirish video fayli kerak` | Yo'l xato yoki fayl yo'q | `python -c "import os; print(os.path.isfile(r'<yo\'l>'))"` bilan tekshir |
| `FFmpeg topilmadi` | PATH'da ffmpeg yo'q | `python tools.py get_logs` bilan tekshir, foydalanuvchiga xabar ber |
| `ffmpeg xato` | Kod deklanmaydi yoki buzuq fayl | `error` oxiridagi ffmpeg matnini o'qi |
| `Montaj sifat tekshiruvidan o'tmadi` | `validation.issues` — o'lcham/davomiylik/ovoz mos emas | `issues` ro'yxatini o'qi; ovoz yo'q bo'lsa kirish kliplarida audio borligini tekshir |
