# SKANER — Conduit, 2026-12-02

Avtomatik faktlar `gate.py scan` dan olinadi; pastdagi xulosalar kodni o'qib yozildi.

<!-- AUTO:START -->
## Avtomatik faktlar

- Fayllar (skaner qilingan): 1008
- Tillar (fayl soni / qator): .py 218/39472, .tsx 24/8861, .html 7/189, .ts 4/520, .js 3/82, .sh 1/72
- Manifest va sozlama fayllari: .gitignore, README.md, backend\package.json, backend\requirements.txt, backend\tests\manual\README.md, frontend\package.json, frontend\tsconfig.json, voice\.gitignore
- Kirish nuqtalari (taxminiy): backend\main.py
- Eng katta fayllar: backend\tools.py (3233), backend\engine\cli_runner.py (1965), backend\main.py (1750), backend\database.py (1499), backend\app_adapter.py (1445)
- Test fayllari: 70
- CI (.github/workflows): bor
- Git: oxirgi commit: 32c1901 feat: avtonom video montaj, universal agent kontrakti, xavfsizlik skani; o'zgartirilgan fayllar: 56
- TODO/FIXME/HACK/XXX belgilari: 0
- MAXFIY QIYMAT GUMONI: 7 ta (qiymat ko'rsatilmaydi):
  - API kalit (sk-...): backend\inspector_executor.py:82
  - API kalit (sk-...): backend\inspector_executor.py:84
  - API kalit (sk-...): backend\tests\test_security.py:51
  - API kalit (sk-...): backend\tests\test_security.py:53
  - API kalit (sk-...): backend\tests\test_security_scan.py:18
  - Kodga yozilgan parol/kalit: backend\tests\test_security_scan.py:18
  - Kodga yozilgan parol/kalit: backend\tests\test_security_scan.py:121
- Xavfli naqshlar (qo'lda tekshirish kerak):
  - jim except (xatoni yutadi): 129 ta, masalan conduit.py:57, conduit.py:370, conduit.py:622
  - shell=True / os.system: 10 ta, masalan .opencode\skills\webapp-testing\scripts\with_server.py:68, .opencode\skills\webapp-testing\scripts\with_server.py:71, backend\app_adapter.py:839
  - eval/exec: 10 ta, masalan backend\live_browser.py:82, backend\live_browser.py:85, backend\live_browser_session.py:107
  - SQL satrni birlashtirish: 6 ta, masalan backend\pipeline.py:283, backend\pipeline.py:320, backend\tests\test_bosqich2.py:56
  - innerHTML / dangerouslySetInnerHTML: 2 ta, masalan frontend\src\app\layout.tsx:47, frontend\src\components\Window1Terminal.tsx:130
  - verify=False (SSL o'chirilgan): 1 ta, masalan backend\tests\test_security_scan.py:22
<!-- AUTO:END -->

## 1. Tuzilma va asosiy oqim

`backend/main.py` API ni ochadi; `backend/engine/kernel.py` maqsadga qarab agent tanlaydi va "3d/model/blender/render/mesh/sahna" so'zlari uchun `sculptor` ni ajratadi. `backend/engine/cli_runner.py::run_real_agent_loop` agentga prompt yuboradi, uning chiqishidagi `VERDICT:` satrini oxirgi natija sifatida o'qiydi va uni DB hamda broadcast ga yozadi. `backend/app_adapter.py` Blender uchun wrapper yaratadi: agent kodi bajarilganda render kechiktiriladi, so'ng bitta render qilinadi va `NEXUS_RENDER_META` chop etiladi. `backend/tools.py::tool_blender_headless` shu adapterga chaqiruv; `check_goal` evidence tekshiradi, lekin faqat chaqirilsa. `backend/workspace_manager.py` agent papkalarini va `history/` arxivini boshqaradi. Muammo shundaki, natijaning haqiqiyligi agent matniga bog'liq, vosita chiqishiDBga yetib bormaydi.

## 2. Zaif va xavfli joylar

`cli_runner.py` taxminan 1213–1227-satrlarda agentning o'z VERDICT matnini tasdiqlovsiz qabul qiladi — bu asosiy alomat ildizi. `backend/tests/test_faza4_adapters_and_sculptor.py` taxminan 106, 169, 193-satrlarda `execute_blender_headless` va `/api/adapter/blender` ni ishchi `workspaces/sculptor/` ga yozadi; `app_adapter.py` taxminan 1085–1090 da `render_snapshot.png` va `generate_model.py` ni har chaqiruvda ustiga yozadi, shuning uchun testlar real izlarni o'chiradi. `tools.py::tool_check_goal` faqat `render`/`model` kalitlari berilsa ishlaydi, asosiy loop esa bunday kalitlarni bermaydi. `cli_runner.py` taxminan 1101–1105 da har sculptor vazifasi boshida fayllarni arxivlaydi; bu 20:11 dagi robot vazifasiga sabab bo'lmagan (funksiya 12/2 10:22 da qo'shilgan), lekin foydalanuvchi uchun kutilmagan xatti-harakat bo'lishi mumkin. Skanner ko'rsatgan 116 jim `except`, 10 `shell=True/os.system`, 8 `eval/exec`, 6 SQL satr birlashtirish gumonlari; ular bu muammoning ildizi emas, lekin keyingi audit uchun ro'yxatda qoladi.

## 3. Test va sifat holati

Avvalgi sessiyalarda backend 46/46 modul yashil bo'lgan (~264.5s), voice 68 test o'tgan, frontend lint/tsc/build OK (1 react-hooks ogohlantirish). Ammo bu testlar ishchi papkaga yozganligi uchun yashil natija ishchi holatni buzgan. `task_c444c18b` DB da PASS, evidence "201808 bytes, 60 meshes", lekin diskda na GLB, na skript yo'q; `render_snapshot.png` test yaratgan oddiy kub (1,174,909 bayt). Ya'ni mavjud testlar muammoni ushlamagan. Keyingi qadam: tuzatishdan oldin fail qiladigan regressiya testlari va keyin to'liq qayta ishga tushirish.

## 4. Bilmaydigan va tekshirilmagan joylar

Agent tool chaqiruvlarining to'liq JSON natijasi logda saqlanmagan, shuning uchun robot vazifasida vosita haqiqatda nima qaytarganini tiklab bo'lmaydi. Vaqt soatlaridagi 10 soatlik farq (DB 20:11, fayl 10:18) sababini aniq izohlaydigan dalil yo'q; shuning uchun freshlik uchun `mtime` ga tayanib bo'lmaydi. `check_goal` ning barcha chaqiruv joylari to'liq o'qilmadi; faqat asosiy loopda chaqirilmasligi tasdiqlandi. Frontend tomoni bu muammoga ta'sir qilmaydi, lekin oxirida build buzilmaganligini tekshirish kerak.
