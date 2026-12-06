# docs — реферат и дополнительные материалы

## Главный файл

**[`referat.docs`](referat.docs)** — единый самодостаточный документ реферата
(Markdown-форматирование внутри файла с расширением `.docs`). Содержит:

- **Введение.**
- **Блок 1. Концепция микросервисов.** Монолит vs микросервисы; когда выгодно
  выносить расчёты; плюсы/минусы калькулятора; Flask-калькулятор + Django-ядро;
  выводы (тарифы меняются чаще моделей; недоступность Flask не роняет систему —
  таймауты + обработка ошибок).
- **Блок 2. ООП и полиморфизм в расчётах.** `Delivery`(ABC) → `FootCourier` /
  `CarCourier` / `ExpressCourier`; общий `calculate_price(distance)` + разное
  поведение; тарифы словами и формулами; почему лучше `if-elif`; Open/Closed;
  `abc`.
- **Блок 3. Протокол HTTP и формат JSON.** `POST` и почему; пример запроса
  (`distance_km`, `delivery_type`); пример ответа (`price`, `currency`); коды
  `200`/`400`/`500`/`405`; Django ↔ Flask; обработка ошибок/таймаутов.
- **В каждом подблоке** к теории добавлено, что реализовано в проекте и где в
  коде: конкретный механизм, файл и функция, что выдаёт каждый сервис, связка с
  демонстрацией.
- **Заключение.**
- **Список литературы.**

Отдельных приложений нет: диаграммы, примеры запрос/ответ, таблицы соответствия,
скриншоты и команды показаны сразу по месту. В начале **«Термины и
обозначения»**; раздел **«Полные примеры запрос/ответ API Flask»**; **«Реализация
в проекте»** (соответствие требованиям, структура репозитория, запуск, тесты,
чек-лист сдачи). **«Сценарий демонстрации на защите»** вынесен отдельно в
`docs/scenariy-demonstracii-na-zashchite.md` и в реферат не входит.

## Изображения

- **`er-diagram.png`** — ER-диаграмма моделей Django (плотный рендер без отступов; в PDF — на всю страницу) (исходник-схема
  в разделе 1.5, `referat.docs`; рендер `npx @mermaid-js/mermaid-cli` +
  Chromium); встроена в текст; на всю страницу в PDF.
- **`sequence-diagram.png`** — диаграмма последовательности
  пользователь → Django → Flask → Django, **1920×1080 (Full HD)**, **пояснения на
  русском**, сокращённые блоки + символы ✅/❌ + `Note` (исходник-схема в
  разделе 1.1); встроена в текст.
- **`screenshots/`** — скриншоты Django Admin (вход, главная, типы курьеров,
  список заказов, форма создания, заказ с ценой из Flask); раздел 1.5.
  Примеры с **русскими адресами** (ул. Ленина, Красная площадь…) и **валютой
  RUB** (`currency`).
- **`referat.pdf`** — `referat.docs`, отрендеренный в **PDF без потерь**
  (Chromium, `printBackground`, изображения встроены base64); ER-диаграмма на
  всю страницу.

## Связанные документы вне `docs/`

- корневой **`README.md`** — обзор проекта, запуск с UV, **контракт API**,
  переменные окружения, структура кода;
- исходные модели — `django_service/orders/models.py`;
- расчётные классы — `flask_service/delivery.py`;
- HTTP-endpoint — `flask_service/app.py`;
- клиент ценообразования и интеграция с админкой —
  `django_service/orders/services.py`, `django_service/orders/admin.py`;
- тесты — `tests/` (`uv run pytest`, 70 тестов).

## Взаимодействие сервисов

```mermaid
sequenceDiagram
    actor User
    participant Django
    participant Flask
    User->>Django: создать заказ
    Django->>Flask: POST /calculate-price {distance_km, delivery_type}
    Flask-->>Django: 200 {price, currency} | 400 | 500
    Django->>Django: сохранить price + currency + status (calculated | error)
    Django-->>User: заказ + сообщение
```

Полная версия с веткой отказа Flask — `sequence-diagram.png`, раздел 1.1.

## Что выдаёт каждый микросервис

**Flask (`flask_service`, порт 5000).** `POST /calculate-price`, JSON:
*(также `GET /` — интерактивная демо-страница в браузере, вызывает тот же
endpoint и показывает сырой запрос/ответ; контракт API не меняется.)*
`{"distance_km":..., "delivery_type":...}` → `200 {"price":..., "currency":
"RUB"}`; `400 {"error":...}` (неверные данные / неизвестный тип);
`500 {"error":"internal server error"}`; `405`. Полиморфный `calculate_price`.
Не хранит состояние; ничего не знает о Django/БД.

**Django (`django_service`, порт 8000).** Django Admin (`/admin/`): списки/формы
`DeliveryType`/`Order`, редиректы + сообщения; **сохранённый `Order`**
(`address`, `distance_km`, `delivery_type`, `status` `new`/`calculated`/`error`,
`price`, `currency`, `created_at`); **исходящий** JSON `{"distance_km","delivery_type"}` во
Flask; хранение в SQLite. При отказе Flask не падает — `status="error"`.
