# Backtest RSI-1h < 30 um 09:00 (28.12.2026)
Ableitung von `backtest_breakout_12.pine` (gleiche Token, `sim`, `add`, `clus`, Zeitabschnitte, 1h-Chart BINANCE:BTCUSDT). Aenderungen:
- Signal statt Ausbruch: `bar_index>250 and wd and h==8 and ta.rsi(C,14)<30` (Kerze 08:00-09:00 Europe/Berlin), Risiko `1.25*ATR14`.
- Kein VWAP-, Volumen- oder Trendfilter. Einstieg zur Eroeffnung der naechsten Kerze.
- `sim` bekommt die Richtung als Parameter: A Long 1.5R/3R, B Short 1.5R/3R, C Long nur Stop, D Short nur Stop.
- Gezaehlt ab 01.01.2025.
