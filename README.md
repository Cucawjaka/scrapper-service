# Project Scrapper Service

## Запуск проекта через docker compose

### 1. Настройка переменных окружения

Создайте файл `.env` в корне проекта и добавьте токены github и stackoverflow:

```bash
cp .env.example .env
```

```env
GITHUB_TOKEN=github-token-here
STACKOVERFLOW_TOKEN=stackoverflow-token-here
```

При желании можно установить 

```txt
TEST_MODE=true
```

и отключить поллинг

### 2. Сборка приложения

```bash
docker compose build
```

### 3. Запуск бота

```bash
docker compose up -d
```

## Запуск интеграционного теста

Для запуска теста необходима следующая строктура

```bash
➜  LinkTracker ls                 
project-bot-service  project-scrapper-service
```

Запуск теста

```bash
cd project-scrapper-service
poetry run pytest -m scrapper_kafka_bot
```

## Запуск проекта нативно

### 1. Установка зависимостей

```bash
poetry install
```

### 2. Настройка переменных окружения

Создайте файл `.env` в корне проекта и добавьте токены github и stackoverflow:

```bash
cp .env.example .env
```

```env
GITHUB_TOKEN=github-token-here
STACKOVERFLOW_TOKEN=stackoverflow-token-here

ACCESS_MODE=IN_MEMORY
```

При желании можно установить 

```txt
TEST_MODE=true
```

и отключить поллинг

### 3. Запуск

```bash
cd src
poetry run python3 -m main
```

## Объяснение настроек топиков

### link-updates

- `num_partitions = 10`. Топик для отправки уведомлений в бот, 10 партиций используются для параллельной обработки
- `cleanup.policy = delete`. Так как топик хранит сообщения об уведомлениях, которые актуальны в течение ограниченного времени
- `retention.ms = 24 часа`. Предполагается, что сообщения будут отправляться достаточно быстро и долго хранить их нет смысла.
- `replication_factor = 3`. Так как кластер состоит из 3 брокеров

### link-updates-dlq

- `num_partitions = 1`. Предполагается ручной разбор ошибок, параллельность не нужна
- `cleanup.policy = delete`. Так как топик хранит сообщения об ошибках, которые перестают быть актуальными после обработки
- `retention.ms = 31 день`. Необходимо долго хранить информацию об ошибках для анализа и исправления
- `replication_factor = 3`. Так как кластер состоит из 3 брокеров

## Нагрузочное тестирование

### Запуск тестов

- без кэширования

```bash
docker compose -p linktracker-test-no-cache -f compose/docker-compose.no-cache.yml up --build -d && \
docker compose -p linktracker-test-no-cache -f compose/docker-compose.no-cache.yml wait k6 --down-project
```

- с кэшированием в Valkey

```bash
docker compose -p linktracker-test-server-cache -f compose/docker-compose.server-cache.yml up --build -d && \
docker compose -p linktracker-test-server-cache -f compose/docker-compose.server-cache.yml wait k6 --down-project
```

### Отчеты

- [Без кэширования, 8 виртуальных пользователей](tests/performance_tests/results/no-cache-8.json)
- [Без кэширования, 16 виртуальных пользователей](tests/performance_tests/results/no-cache-16.json)

- [С кэшированием в Valkey, 8 виртуальных пользователей](tests/performance_tests/results/server-cache-8.json)
- [С кэшированием в Valkey, 16 виртуальных пользователей](tests/performance_tests/results/server-cache-16.json)


### Анализ отчетов

При 8 виртуальных пользователях видно, что добавление кэша значительно улучшает среднее и p50 время ответа при чтении ссылок, однако p99 изменяется незначительно, так как такие запросы, скорее всего, тоже ходят в базу данных. Также увеличивается rps на добавление ссылок, за счет снижения нагрузки на чтение с базы данных, однако время выполнения /post запросов возрастает, так как появляется необходимость инвалидировать кэш

При 16 пользователях, время ответа сервиса увеличивается по сравнению с временем при меньшем количестве пользователей, но 500 ошибки не появляются. Добавление кэша аналогично улучшает время ответа, особенно заметно более сильное снижение p99

Таким образом, добавление кэширования ускоряет операции чтения, но при этом замедляет операции записи