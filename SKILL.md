---
name: moex-fundamentals
description: Use when the user asks for fundamental analysis, valuation, or screening of Moscow Exchange shares (MOEX / Московская биржа / акции РФ) — multipliers P/E, P/B, P/S, EV/EBITDA, ROE, ROA, EBITDA margin, debt/EBITDA, dividend yield and history, market cap, or price history. Run the bundled Python CLI `python3 -m moex_fundamentals <command>` to fetch MOEX ISS and Smart-lab data; no API keys are required.
---

# Фундаментальный анализ акций Московской биржи

Скилл выполняет фундаментальный анализ и скрининг акций Мосбиржи (рынок TQBR).
Данные берутся из двух открытых источников без API-ключей:

- **MOEX ISS API** — котировки, параметры бумаг, дневные свечи (история цен), список акций;
- **Smart-lab.ru** — фундаментальные мультипликаторы (P/E, P/B, P/S, EV/EBITDA, ROE, ROA, рентабельность EBITDA, долг/EBITDA) и история дивидендов.

Весь код — в каталоге `moex_fundamentals/`, только стандартная библиотека Python 3.

## Как запускать

Из корня этого скилла выполняй команды через `python3 -m moex_fundamentals`. Не пиши HTTP-запросы вручную — используй CLI.

| Команда | Что делает |
|---|---|
| `python3 -m moex_fundamentals screen [фильтры]` | Скрининг всего рынка по мультипликаторам |
| `python3 -m moex_fundamentals analyze TICKER` | Разбор одной бумаги (мультипликаторы, дивиденды, динамика) |
| `python3 -m moex_fundamentals history TICKER [--from --till]` | Статистика цен по истории (52 недели, доходность 1м/3м/12м) |
| `python3 -m moex_fundamentals list [--top N]` | Список акций TQBR |

### screen — фильтры

```
--min-pe --max-pe --min-pb --max-pb --min-ps --max-ps
--min-ev-ebitda --max-ev-ebitda
--min-roe --max-roe --min-roa --max-roa
--min-div-yield --max-div-yield
--min-market-cap --max-market-cap      (млрд ₽)
--min-ebitda-margin --max-ebitda-margin
--max-debt-ebitda
--sort {market_cap,pe,pb,ev_ebitda,roe,roa,div_yield,ebitda_margin,debt_ebitda,...}
--top N  --asc  --format {text,json,csv}
```

Примеры:

```bash
python3 -m moex_fundamentals screen --min-div-yield 8 --sort div_yield --top 10
python3 -m moex_fundamentals screen --max-pe 5 --min-market-cap 100 --sort market_cap
python3 -m moex_fundamentals screen --min-ev-ebitda 1 --max-ev-ebitda 10 --format json
python3 -m moex_fundamentals analyze SBER
python3 -m moex_fundamentals analyze LKOH --format json
python3 -m moex_fundamentals history SBER --from 2023-01-01 --till 2023-12-31
```

## Что показывать пользователю

- Для `analyze` — переведи вывод в краткое резюме: мультипликаторы, дивидендная
  доходность, динамика за 12 месяцев. Отмечай, что `P/S` и `EV/EBITDA` у банков
  (Сбер, ВТБ) отсутствуют, а `ROE`/`ROA` отсутствуют у небанков — это особенность источника.
- Для `screen` — покажи таблицу и поясни, какие фильтры применены. При сортировке
  бумаги без нужного показателя всегда идут в конец.
- Капитализация из Smart-lab и из ISS (цена × количество акций) может немного
  расходиться — это нормально, показывай обе при необходимости.

## Важные ограничения

1. **Не является индивидуальной инвестиционной рекомендацией.** Скилл только
   собирает и считает данные; решение принимает пользователь.
2. Данные Smart-lab показываются «как есть»: у неликвидных бумаг возможны
   экстремальные или нулевые значения (например, дивидендная доходность выше 100%
   или нулевая капитализация) — не «чини» их, а предупреди, если значение
   выглядит аномальным.
3. Исторические свечи ISS отдаёт до 500 записей на запрос; по умолчанию берётся
   окно ~600 дней, чего достаточно для 52-недельных и 12-месячных показателей.
4. При SSL-ошибках в корпоративных сетях скилл автоматически повторяет запрос без
   проверки сертификата. Явно управлять можно переменной `MOEX_SSL_VERIFY=0/1`.
5. Для воспроизводимых тестов скилл поддерживает офлайн-режим: переменная
   `MOEX_OFFLINE_DIR` (или `--offline-dir`) читает заранее сохранённые снимки
   данных из `tests/fixtures/`.

## Тесты

```bash
python3 -m unittest discover -s tests -t .
```

Фикстуры — реальные исторические снимки (свечи 2022–2023, фундаментальная таблица
Smart-lab, история дивидендов). Пересборка снимков: `python3 tools/build_fixtures.py`.
