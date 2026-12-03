# OZIM

## 1. Bu ishni qilish uchun menda hozir nima yetishmaydi?

Haqiqiy 3D artefaktlarning qayerda yaratilganini bilish uchun to'liq log yetishmaydi: agent tool chaqiruvlarining JSON natijasi saqlanmagan. Shuning uchun avval kod yo'llarini o'qib, qaysi funksiya qaysi faylni yozishini aniqlandim va etishmaydigan dalil o'rniga tekshiruv funksiyasi yozish rejalandi.

## 2. Mutaxassis darajasiga yetish uchun nimani bilishim yoki ishlatishim kerak?

Blender headless render, GLB strukturasidagi JSON chunk, Pytest `tmp_path`/`monkeypatch`, FastAPI TestClient va agent loopning VERDICT o'qish tartibini bilishim kerak. Bularning hammasi loyihada mavjud va avvalgi sessiyalarda ishlatilgan; yangi texnologiya o'rganish talab qilinmaydi.

## 3. Unumdorligimni qanday oshiraman?

`read`/`grep` bilan aniq funksiyalarni topish, `gate.py scan` faktlari, 5 mustaqil subagent tanqidi va kichik tajribalar (test qo'lda ishga tushirish) eng samarali usul. Internet qidiruvi mavjud bo'lsa-da, 402 xato berganligi uchun rasmiy hujjatlarni `webfetch` bilan o'qidim va bu MANBALAR.md ga yozildi.

## 4. Bu loyiha uchun o'zim nimalarni avtomatlashtira olaman?

Tekshiruvni avtomatlashtiraman: `validate_render_image` va `inspect_model_file` chaqirib, agent matni bilan solishtirish; test izolyatsiyasini `tmp_path` bilan avtomatlashtirish; arxivlash hisobotini avtomatik logga yozish. Qo'lda faqat yakuniy E2E vazifa va vizual ko'rik qoladi.

## 5. Jonsiz, yoqimsiz natijadan qanday qochaman?

Oddiy kub renderi haqiqiy natija emas; shuning uchun tasvirning ranglar soni, kontrast va o'lchami tekshiriladi, GLB dagi mesh soni talab qilinadi. Foydalanuvchiga natija fayl yo'li va hajmi bilan ko'rsatiladi. Arxivlashda fayl o'chirilmaganligi ochiq aytiladi, shunda natija "g'oyib bo'ldi" degan taassurot qoldirmaydi.

## 6. Berilgan ishni qanday qilib to'liq va sifatli yetkazaman?

Har bir o'zgarish uchun avval fail qiladigan test yozaman, keyin ildiz sababini tuzataman, so'ng butun to'plamni qayta ishga tushiraman. Natijalar TEST.md ga haqiqiy chiqish bilan yoziladi; DEBUG.md da besh maydon to'ldiriladi; `gate.py verify` OK bermaguncha "tayyor" deyilmaydi.

## 7. Qaysi joyda foydalanuvchi yordami yoki ruxsati shart, qaysi joyda mustaqil ishlay olaman?

Foydalanuvchi doirani tasdiqladi; keyin to'liq REJA ko'rsatilib, alohida "ha" olinadi. Reja o'zgarsa qayta tasdiq so'raladi. Kod o'zgartirish, test yozish va hujjatlarni yangilash mustaqil bajariladi; xavfli o'chirish yoki tashqi xizmat kalitlariga tegish uchun ruxsat so'ralmaydi, chunki ular rejaga kirmaydi.

## 8. Kamchiliklar

yetishmaydi: agent tool natijalari logda saqlanmaydi -> qanday olaman: verifikator haqiqiy fayllarni o'qib, natijani DB ga yozadi -> holat: rejalashtirildi, hali kod yozilmadi
yetishmaydi: testlar ishchi papkaga yozadi -> qanday olaman: tmp_path va monkeypatch bilan izolyatsiya qilaman -> holat: rejalashtirildi, hali kod yozilmadi
yetishmaydi: besh mustaqil tanqid natijasi -> qanday olaman: parallel subagentlarga alohida roller beraman -> holat: boshlandi, natijalar kutilmoqda
