# demo-savdo

BTC va ETH boʻyicha virtual savdo boti va uning sahifasi. Real pul ham, birja hisobi ham, API kalit ham ishlatilmaydi.

**Sayt:** https://ruzmatjs.github.io/demo-savdo/

- Bot GitHub Actionsʼda ishlaydi. Jadval yarim soatlik, lekin GitHub amalda uni odatda 5–8 soatda bir ishga tushiradi: `.github/workflows/bot.yml`. Qoʻlda yoqish uchun Actions → Demo bot → Run workflow.
- Qoidalar `backtest.py` da, demo sozlamasi `demo/sozlama.json` da. Demo davomida ularni oʻzgartirmang.
- Holat: `demo/holat.md`, voqealar: `demo/jurnal.txt`, yopilgan savdolar: `demo/savdolar.csv`.
- Kompyuterda bir marta ishga tushirish: `python bot.py once`. Qoʻshimcha paket kerak emas.
- `test_bot.py`, `checks.py` va `backtest.py` uchun avval `python download.py` bilan toʻliq narx tarixini yuklang.

## Tez demo

`tez/` da alohida virtual hisob: 5 ta coin, oʻsishga ham, tushishga ham, har 5 daqiqada bitta savdo. Sahifasi: https://ruzmatjs.github.io/demo-savdo/tez/

- Hisob-kitob `tez/engine.js` da. Uni GitHub Actions ham, sahifaning oʻzi ham ishlatadi: Actions holatni `demo/tez.json` ga saqlaydi, sahifa esa oʻsha joydan hozirgi vaqtgacha oʻzi davom ettiradi. Jadval kechiksa ham savdolar yoʻqolmaydi.
- Oʻtgan 60 kunda sinash: `node tez/bot.js sinov 60`. Testlar: `node --test tez/test.js`.
- Asosiy demo qoidalari va hisobiga taʼsir qilmaydi.
