# Figma Instrument Checker

PASS faqat quyidagi shartlar **hammasi** bajarilganda beriladi:

1. `success: true` va `preview_ok: true`.
2. `synced: false` — natija lokal, Figma cloud'ga yozilmagan.
3. `frames >= 1` va `elements >= 5`.
4. `preview_path` diskda mavjud va hajmi > 10 KB.
5. Kamida bitta SVG fayl va JSON spec mavjud.

## Tekshiruv

```bash
python tools.py check_goal "<vazifa matni>" "{\"preview\": \"<png>\", \"spec\": \"<json>\"}"
```

`check_goal` `verdict: FAIL` qaytarsa — natija FAIL, hatto doer "bajarildi"
degan bo'lsa ham.

## Dalil yangiligi

Faqat **shu vazifa** uchun yaratilgan artefakt dalil bo'ladi. Eski yoki
`history/` ichidagi fayl dalil emas.

## Hisobot formati

Oxirgi qator aynan:

```
VERDICT: PASS <preview yo'li> <hajm> <frames/elementlar/SVG soni> synced:false
```

yoki

```
VERDICT: FAIL <qaysi shart bajarilmadi>
```
