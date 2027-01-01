# Trade-Journal
- `trade_journal.csv`: fortlaufendes Journal. Neue Zeilen hier anhaengen, keine neue Datei anlegen.
- `backtests.csv`: alle Backtests. Skript: `tools/backtest_intraday.py`.
- `archiv/`: Originaldateien der frueheren Laeufe (je ein eigener Branch).

`nachgerechnet`: alte Watchlist-Signale, geprueft an 15m-Kerzen (Stop zuerst, 50 % an TP1, Exit 16:00 MEZ,
0,10 % Gebuehren, Einsatz max. 1000 USD und 20 USD Risiko). Zusatzbedingungen wie BTC-VWAP sind nicht geprueft.
Geprueft: 24 Signale fuer BTC, ETH, SOL, XRP, ZEC vom 12.11. bis 22.12.2026. Nicht ausgeloeste stehen nur im Archiv.
MAE/MFE umfassen die ganze Ausstiegskerze.

`tools/scan_1h.pine`: Marktscan in einem Aufruf (Chart BINANCE:BTCUSDT, 1m, `return_bars` 17). Jede 1m-Kerze liefert ein Feld (`i`) fuer alle Token.
Setup `24h-Gewinner` am 01.01.2027 verworfen (596 Faelle, 28 Token, netto +0.03 R).
