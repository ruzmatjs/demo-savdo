# demo-savdo

BTC va ETH boʻyicha virtual savdo boti va uning sahifasi. Real pul ham, birja hisobi ham, API kalit ham ishlatilmaydi.

**Sayt:** https://ruzmatjs.github.io/demo-savdo/

- Bot GitHub Actionsʼda ishlaydi. Jadval yarim soatlik, lekin GitHub amalda uni odatda 5–8 soatda bir ishga tushiradi: `.github/workflows/bot.yml`. Qoʻlda yoqish uchun Actions → Demo bot → Run workflow.
- Qoidalar `backtest.py` da, demo sozlamasi `demo/sozlama.json` da. Demo davomida ularni oʻzgartirmang.
- Holat: `demo/holat.md`, voqealar: `demo/jurnal.txt`, yopilgan savdolar: `demo/savdolar.csv`.
- Kompyuterda bir marta ishga tushirish: `python bot.py once`. Qoʻshimcha paket kerak emas.
- `test_bot.py`, `checks.py` va `backtest.py` uchun avval `python download.py` bilan toʻliq narx tarixini yuklang.
