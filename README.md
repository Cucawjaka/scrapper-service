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