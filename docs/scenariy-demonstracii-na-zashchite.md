# Сценарий демонстрации на защите

Отдельный файл для подготовки к сдаче. В реферат (`docs/referat.docs`) не входит.
Соответствует п. 4.5 задания; команды запуска в `README.md`, примеры API в
реферате, раздел "Полные примеры запрос/ответ API Flask", скриншоты в реферате,
раздел 1.5, диаграммы в разделах 1.1 и 1.5.

1. Запустить Flask-сервис, затем Django-сервис.

   ```powershell
   uv sync
   uv run flask --app flask_service.app run --port 5000
   uv run python django_service/manage.py migrate
   uv run python django_service/manage.py createsuperuser
   uv run python django_service/manage.py runserver 8000
   ```

2. Через админку создать типы курьеров (`/admin/orders/deliverytype/`):
   `foot`/`car`/`express` (код + человекочитаемое имя; коды совпадают с реестром
   Flask-сервиса). Скриншоты в `docs/screenshots/`.
3. Через админку создать заказ (`/admin/orders/order/add/`): адрес, расстояние,
   тип доставки.
4. Показать, что цена пришла из Flask-сервиса и сохранилась в заказе: статус
   `calculated`, поле `price`, поле `currency`, сообщение `Price calculated by
   Flask: 360.00 RUB.`; можно сверить с прямым HTTP-запросом (curl /
   Invoke-RestMethod).
5. Сравнить стоимость для разных типов доставки при одном расстоянии: при
   `distance_km = 5.2` `foot` 200.00, `car` 360.00, `express` 540.00 RUB.
6. Объяснить полиморфизм на своих классах (раздел 2 реферата): один вызов
   `calculate_price(distance)`, разное поведение у `FootCourier` / `CarCourier` /
   `ExpressCourier`, выбор класса через реестр `DELIVERY_TYPES`, абстрактный
   `Delivery`.
7. (Желательно) добавить новый тип тарифа только во Flask-сервис, показать, что
   ядро Django-сервиса почти не меняется. Раздел 2.5 реферата.
8. (Дополнительно) показать устойчивость: остановить Flask-сервис, создать заказ;
   заказ сохраняется со `status="error"`, понятное сообщение, Django-сервис не
   падает.

---

## Тесты

`uv run pytest`. Сейчас 70 тестов, все проходят. Тесты лежат в `tests/`, три
файла. Сборка `uv run python django_service/manage.py check`, миграции `migrate`.

**`tests/test_flask_delivery.py`.** Юнит-тесты Flask-сервиса и классов тарифов,
без поднятия Flask, без Django и без базы данных. `Delivery` абстрактный
(`test_base_class_is_abstract`, нельзя создать `Delivery()`, `TypeError`),
общий интерфейс `calculate_price` + `code`/`name` (`test_base_class_defines_common_interface`).
Формулы тарифов: `FootCourier` фиксированная `fixed_price = 200` независимо от
расстояния; `CarCourier` `base_rate + per_km_rate * km` = `100 + 50*km`, `100`
при нуле; `ExpressCourier(CarCourier)` `(100 + 50*km) * 1.5`, `multiplier = 1.5`,
переиспользование авто через `super()` (`test_express_inherits_car_courier`,
`test_express_is_car_times_multiplier`). Полиморфизм: один и тот же
`calculate_price(distance)`, разный результат, вызов через базовый тип
(`test_same_distance_different_types_different_price`,
`test_polymorphic_call_through_base_type`); при одном `distance_km = 5.2`
`foot` 200, `car` 360, `express` 540. Деньги `Decimal`, `_money` округление
`0.01` `ROUND_HALF_UP`, `distance_km` `Decimal(str(...))`; `CURRENCY = "RUB"`
(`test_currency_constant`). Реестр `DELIVERY_TYPES`, `create_delivery(code)`
(`test_registry_maps_codes_to_classes`), неизвестный код `UnknownDeliveryType`
(`test_unknown_delivery_type_raises`). Open/Closed: добавить `EcoCourier` +
запись в реестр, вызывающий код не правится
(`test_open_closed_new_tariff_without_touching_callers`). Граничные случаи:
нулевое расстояние, дробное, целое.

**`tests/test_flask_app.py`.** HTTP-контракт Flask через тестовый клиент.
`POST /calculate-price`. Успех `HTTP 200`, тело `{"price": <число>, "currency": "RUB"}`
(`test_success_car`, `test_success_all_types_same_distance`, `test_integer_distance_accepted`,
`test_zero_distance`; `jsonify(price=float(price), currency=CURRENCY)`). `price`
число, округлён `0.01`. Неверный ввод `HTTP 400`, тело `{"error": "<причина>"}`
(`_validate_payload`; `test_invalid_payloads_return_400`, `test_error_body_is_json`):
невалидный JSON (`{not json`, `test_invalid_json_body_returns_400`), пустое тело
(`test_empty_body_returns_400`), тело не-объект (`[1, 2]`, `"x"`, `5`,
`test_body_must_be_object_not_array_or_scalar`), отсутствие поля, `distance_km`
не число / отрицательное / не конечное (`NaN`/`Infinity`,
`test_nan_and_infinity_distance_rejected`) / `bool` / строка, `delivery_type`
пустой/не строка, неизвестный тип (`test_unknown_delivery_type_returns_400`,
`unknown delivery type`), ошибка расчёта (`test_uncomputable_price_returns_400`,
`cannot calculate price for the given data`). Неверный метод `HTTP 405`
(`test_wrong_method_returns_405`, `GET` -> `405`). Ошибка сервера `HTTP 500`
`{"error": "internal server error"}` (`@app.errorhandler(500)`,
`test_internal_error_returns_json_500`, JSON вместо HTML). `GET /` демо-страница
(`test_interactive_demo_page`).

**`tests/test_orders.py`.** Django-сервис. Модели `DeliveryType`, `Order`
(`test_delivery_type_str_and_unique_code`, `test_order_defaults`,
`test_order_status_choices`, `test_models_registered_in_admin`): `code` уникален,
`Order.delivery_type` `ForeignKey(PROTECT)`, `related_name="orders"`,
`MinValueValidator(0)`, `max_digits`, `decimal_places`, `ordering`, `auto_now_add`,
статус `new` по умолчанию -> `calculated`/`error`, `price`/`currency` nullable,
`__str__`. Клиент ценообразования `calculate_price` / `apply_pricing`
(`django_service/orders/services.py`). Формирование запроса
(`test_calculate_price_builds_request_and_reads_response`): `url = FLASK_SERVICE_URL
+ /calculate-price`, `rstrip("/")` (`test_url_trailing_slash_stripped`), payload
`{"distance_km": float(...), "delivery_type": code}`, `Content-Type`, `requests.post(json=...)`,
таймаут `FLASK_TIMEOUT_SECONDS`. Ответ `HTTP 200` + валидное тело -> `_extract_price`
(число, конечное, не меньше 0, не `bool`, `Decimal`, `quantize 0.01`, `MAX_PRICE`),
`currency`. Отказ fail-closed (`test_calculate_price_fails_closed_on_bad_flask_responses`):
не-200, `_error_detail`, невалидный JSON, неполный ответ, невалидный `price`/
`currency`. Сетевые ошибки `requests.RequestException` (`test_calculate_price_network_error_fails_closed`,
`Flask service unreachable`) -> `PricingResult(ok=False)`. Успех `apply_pricing`
(`test_apply_pricing_success`): `price`, `currency`, `status="calculated"`. Отказ
(`test_apply_pricing_failure_marks_error_and_clears_price`): `price=None`,
`currency=None`, `status="error"`. Интеграция с админкой `OrderAdmin.save_model`
(`apply_pricing` ДО `obj.save()`, `messages.success`/`messages.error`):
`test_admin_order_creation_calls_flask_and_saves`,
`test_admin_order_creation_flask_down_saves_error_no_crash` (Flask недоступен,
заказ сохранён со `status="error"`, не падение),
`test_admin_unknown_delivery_code_saves_error`. Сообщения `Price calculated by
Flask: <цена> <валюта>.` / `Price calculation failed: <причина>. Order saved with
status 'error'.`.
