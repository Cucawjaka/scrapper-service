# PromQL запросы

## Standard metrics

### HTTP-запросы и ошибки в секунду
1) `sum by (app_name) (rate(requests_total{app_name=~"$application", status_code=~"2.."}[1m]))` - считает количество запросов в секунду за последнюю минуту с ответом 2xx и агрегирует их по имени приложения

2) `sum by (app_name) (rate(requests_total{app_name=~"$application", status_code=~"4..|5.."}[1m])) or 0 * sum by (app_name) (rate(requests_total{app_name=~"$application"}[$__rate_interval]))` - считает количество запросов в секунду за последнюю минуту с ответами 4xx и 5xx и агрегирует их по имени приложения

### Длительность HTTP-запросов p50/p95/p99
1) `histogram_quantile( 0.50, sum by (le, app_name) (rate(request_processing_time_bucket{app_name=~"$application"}[$__rate_interval]))) * 1000` - считает 50 перцентиль времени обработки запроса, агрегирует результат по имени приложения и переводит значение в мс

2) `histogram_quantile( 0.95, sum by (le, app_name) (rate(request_processing_time_bucket{app_name=~"$application"}[$__rate_interval]))) * 1000` - считает 95 перцентиль времени обработки запроса, агрегирует результат по имени приложения и переводит значение в мс

3) `histogram_quantile( 0.99, sum by (le, app_name) (rate(request_processing_time_bucket{app_name=~"$application"}[$__rate_interval]))) * 1000` - считает 99 перцентиль времени обработки запроса, агрегирует результат по имени приложения и переводит значение в мс

### Использование памяти хоста: RAM/SWAP
1) `node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes` - считает обьем используемой RAM на хосте, вычитая из общего обьема количество свободной памяти

2) `node_memory_SwapTotal_bytes - node_memory_SwapFree_bytes` - аналогично, со SWAP

### Использование памяти хоста, %
1) `100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)` - считает процент использованной памяти

2) `100 * (1 - node_memory_SwapFree_bytes / node_memory_SwapTotal_bytes)` - аналогично, со SWAP

## Business metrics

### Количество пользовательских сообщений в секунду
1) `sum(rate(user_messages_total{job=~"$application"}[$__rate_interval]))` - считает количество пользовательских сообщений секунду за интервал, установленный графаной

### Время обработки одной команды
1) `histogram_quantile(0.50, sum by (le, scope, scope_type) (rate(command_duration_ms_total_bucket{job="$application"}[$__rate_interval])))` - считает 50 перцентиль времени обработки команды, агрегирует результат по имени приложения

2) `histogram_quantile(0.95, sum by (le, scope, scope_type) (rate(command_duration_ms_total_bucket{job="$application"}[$__rate_interval])))` - считает 95 перцентиль времени обработки команды, агрегирует результат по имени приложения

3) `histogram_quantile(0.99, sum by (le, scope, scope_type) (rate(command_duration_ms_total_bucket{job="$application"}[$__rate_interval])))` - считает 99 перцентиль времени обработки команды, агрегирует результат по имени приложения

### Количество запросов к боту в Telegram
1) `sum by (command) (rate(command_requests_total{job="$application"}[$__rate_interval]))` - считает команды, отправленные пользователями боту в секунду, агрегирует по названию команды

### Отправленные нотификации
1) `sum(rate(sent_notification_total{job=~"$application"}[$__rate_interval]))` - считает среднее количество отправленных уведомлений в секунду от бота к пользователю 

### Время работы одной операции scrape
1) `histogram_quantile(0.50, sum by (le, scope_type) (rate(request_duration_ms_total_bucket{job=~"$application",scope="external_source"}[$__rate_interval])))` - считает 50 перцентиль времени выполнения запроса во внешние апи, агрегирует по типу источника

2) `histogram_quantile(0.95, sum by (le, scope_type) (rate(request_duration_ms_total_bucket{job=~"$application",scope="external_source"}[$__rate_interval])))` - считает 95 перцентиль времени выполнения запроса во внешние апи, агрегирует по типу источника

3) `histogram_quantile(0.99, sum by (le, scope_type) (rate(request_duration_ms_total_bucket{job=~"$application",scope="external_source"}[$__rate_interval])))` - читает 99 перцентиль времени выполнения запроса во внешние апи, агрегирует по типу источника

### Количество активных ссылок в бд
1) `(links_on_track_total{job=~"$application"})` - считает количество активных ссылок, которые опрашиваются scrapper service

# Примеры дашбордов

- [Работа алерта](dashboards_examples/alert.png)
- [Бизнес метрики bot service](dashboards_examples/bot-business.png)
- [Бизнес метрики scrapper service](dashboards_examples/scrapper-business.png)
- [Общие метрики](dashboards_examples/standard.png)

# JSON конфиги дашбордов

- [Бизнес метрики](dashboards/business/business.json)
- [Общие метрики](dashboards/standard/standard.json)

# Запуск

Запуск осуществляется вместе с основным приложением через docker compose:

`docker compose up -d`

После этого в браузере доступны [графана](http://localhost:3000) и [прометеус](http://localhost:9090)
