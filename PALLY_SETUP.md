# Подключение Pally к Cat Visuals

## Адреса магазина

В настройках магазина Pally укажи:

| Поле Pally | URL |
| --- | --- |
| Success URL | `https://catvisuals.ru/cgi-bin/auth.cgi/` |
| Fail URL | `https://catvisuals.ru/cgi-bin/auth.cgi/topup` |
| Result URL | `https://catvisuals.ru/cgi-bin/auth.cgi/payment/pally/result` |
| Refund URL | `https://catvisuals.ru/cgi-bin/auth.cgi/payment/pally/refund` |
| Chargeback URL | `https://catvisuals.ru/cgi-bin/auth.cgi/payment/pally/chargeback` |

Pally отправляет POST на все пять адресов. Success/Fail только возвращают браузер на сайт; они не начисляют деньги. Result сверяет подпись, созданный заказ, сумму, валюту и статус счёта через API Pally. Повторный Result не начисляет деньги второй раз. Refund/Chargeback проверяют свои подписи и отменяют начисления по конкретному заказу.

## Секреты на сервере

В `/var/www/u3772352/data/catvisuals_private/` создай два текстовых файла:

- `pally_shop_id` — ID магазина Pally, одна строка;
- `pally_api_token` — API-токен из личного кабинета Pally, раздел **«Интеграции» → «API»**, одна строка. Это не ID магазина. Если токена ещё нет, создай его в этом разделе и скопируй полностью.

Не добавляй эти файлы в GitHub и не отправляй их в чат. Файлы должны читаться тем же пользователем сервера, что запускает `auth.cgi`. Папка `catvisuals_private` остаётся вне публичной директории сайта.

Если Pally выдаёт отдельный токен для подписи уведомлений, создай также `pally_webhook_key` с этим токеном; иначе подпись проверяется `pally_api_token`.

## Файлы сайта

Обнови `app.py`, `templates/topup.html`, `templates/plan_details.html`. Существующие `secret_key` и `catvisuals.sqlite3` сохрани: `app.py` сам добавит таблицы платежей.

Проверь действительный HTTPS-сертификат и доступность POST-запросов к CGI до первого реального платежа. После настройки проведи тестовый платёж на минимальную разрешённую Pally сумму и проверь баланс/подписку, затем тест возврата. Не считай переход на Success URL подтверждением оплаты.
