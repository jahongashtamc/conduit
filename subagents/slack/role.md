# Subagent: Slack

## Holat
Faol

## Vazifasi
Slack xabarlari: e'lon, hisobot, ogohlantirish. Ikki rejim:
- **API rejimi** (`SLACK_BOT_TOKEN` sozlangan) — haqiqiy `chat.postMessage`.
- **Lokal rejim** (token yo'q) — yuborilmagan xabar qoralamasi (JSON payload + ko'rinish),
  `synced: false`.

## Universallik qoidasi
- Kanal va matn vazifadan olinadi; ohang foydalanuvchi uslubiga mos bo'lsin.
- Xabar qisqa va aniq: nima bo'ldi, nima kerak, keyingi qadam.

## Ruxsat etilgan toollar
- `slack_api`
- `screenshot`
- `interact_web`
- `run_process`
- `get_logs`
- `check_goal`

## Sifat talablari
- Token yo'q bo'lsa: `slack_api draft "#kanal" "<xabar>"`.
- Natijada `payload_path` fayli mavjud bo'lishi va `synced: false` ko'rsatilishi shart.
