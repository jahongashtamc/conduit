# LOYIHA — Conduit agent natijalarini haqiqiy dalil bilan tasdiqlash

## 1. MVP talablari [QIDIRUV]

Minimal ishlaydigan tizim: agent bergan yakuniy natija matniga emas, diskdagi haqiqiy artefaktlarga asoslanadi. Har bir 3D vazifa uchun yangi PNG renderi va yangi GLB fayli mavjud bo'lishi, ular o'qilishi va agent da'vo qilgan hajm/mesh soni bilan mos kelishi shart. Mos kelmasa vazifa PASS bo'lmaydi, foydalanuvchiga aniq sabab ko'rsatiladi. Testlar ishchi papka va ishchi bazaga yozmasligi kerak. Manbalar MANBALAR.md da.

## 2. Foydalanuvchi aynan nimani xohlayapti va qanday ishlashi kerak? [FOYDALANUVCHIDAN SO'RA]

Foydalanuvchi o'zbekcha yozdi: 3D model yaratish sekin va yomon, keyin "universal emas", so'ng "@deep-plan avvalo muammolar juda kop ku" dedi. U "hammasini" tuzatishni tanladi va keyingi savolga "Ha, shu" deb javob berdi. Demak, u soxta "tayyor" xabarini emas, haqiqiy fayl ko'rsatadigan, har xil mavzuda ishlaydigan, xatosini ochiq aytadigan tizim xohlaydi.

## 3. Loyiha qismlarga qanday bo'linadi va eng kichik ishlaydigan qism qaysi?

`cli_runner.py` agent javobini o'qiydi, `app_adapter.py` Blender scriptini bajaradi va PNG yozadi, `tools.py` GLB/evidence tekshiradi, `workspace_manager.py` papkalarni boshqaradi, DB esa natijani saqlaydi. Eng kichik qism: bitta 3D vazifa oxirida `validate_render_image` va `inspect_model_file` chaqirib, natijani DB ga yozish. Bu qism ishlamasa, qolgan barcha yaxshilashlar bekor ketadi, shuning uchun avval shundan boshlanadi.

## 4. Har funksiya uchun eng qisqa to'g'ri yechim qaysi?

Yangi katta framework kerak emas: loyihada `validate_render_image`, `inspect_model_file`, `check_goal` va `archive_generated_artifacts` allaqachon bor. Eng qisqa yechim ularni majburiy chaqiradigan kichik verifikator funksiyasi va test izolyatsiyasi uchun `tmp_path` fixtures. Bu usullar allaqachon o'rnatilgan Python/Pytest/Blender stack ichida ishlaydi, yangi paket o'rnatish talab qilinmaydi.

## 5. Bozorda o'xshashlari bormi? Qaysi ustunliklarni taklif qila olaman?

Agentlar natijasini vosita chiqishi bilan tasdiqlash keng tarqalgan amaliyot: rasmiy agent qo'llanmada natijani tool natijalaridan olish tavsiya qilinadi; Pytest har test uchun alohida `tmp_path` beradi; OWASP kiritilgan ma'lumotni ishonchli deb bilmaslikni talab qilinadi. Bizning ustunlik (TAKLIF, tasdiqlanmagan): agentning o'z da'vosi emas, diskdag artefakt asosida FAIL qo'yish. Bu taklif faqat foydalanuvchi ma'qullaganda qo'shiladi.

## 6. Kiberxavfsizlik tomondan nimalar qilinishi kerak?

Agent bergan fayl yo'li to'g'ridan-to'g'ri o'qilmasligi kerak: faqat ishchi papka ichidagi, tasdiqlangan kengaytma va katta bo'lmagan fayllar qabul qilinadi. GLB JSON chunki cheklangan hajmda o'qiladi, symlink va papkadan chiqish rad etiladi. Testlar vaqtinchalik papka va alohida DB ishlatadi, shuning uchun ishchi ma'lumot buzilmaydi. Maxfiy kalitlar logga yozilmaydi; manbalar MANBALAR.md da.

## 7. "Tayyor" deyish mezoni nima?

`gate.py check` va `gate.py verify` OK berishi; tuzatishdan oldin fail qiladigan regressiya testlari qo'shilishi; to'liq backend testlari yashil bo'lishi; voice va frontend tekshiruvlari buzilmasligi; real E2E vazifada PNG va GLB diski mavjud bo'lib, DB da haqiqiy hajm/mesh yozilishi; arxivlash xabari foydalanuvchiga ko'rinishi. Tekshirilmagan narsa "tekshirilmadi" deb yoziladi.
