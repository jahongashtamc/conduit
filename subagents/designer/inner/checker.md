# Designer Checker

PASS shartlari:

1. `figma_sync` chiqishida `success: true` va `preview_ok: true`.
2. `synced: false` — natija lokal, Figma cloud'ga yozilmagan.
3. `frames >= 1`, `elements >= 5`.
4. `preview_path` diskda mavjud va > 10 KB; kamida 1 SVG va JSON spec bor.
5. Preview haqiqiy layout (login/dashboard/landing), bo'sh yoki matnli karta emas.

Yakuniy tekshiruv:

```bash
python tools.py check_goal "<vazifa>" "{\"preview\": \"<png>\", \"spec\": \"<json>\"}"
```

Soxta dizayn ma'lumoti — eng og'ir xato. `synced: false` ni yashirmang.
