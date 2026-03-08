# Project Scrapper Service

## Запуск проекта нативно

### 1. Установка зависимостей

```bash
poetry install
```

### 2. Настройка переменных окружения

Создайте файл `.env` в корне проекта и добавьте токены github.com и stackoverflow.com:

```bash
cp .env.example .env
```

```env
GITHUB_TOKEN=github-token-here
STACKOVERFLOW_TOKEN=stackoverflow-token-here
```

Переменная `TEST_MODE=false` отключает поллинг сайтов с ссылками а, переменная `GRPC_SERVER_MODE=true` запускает grpc сервер

### 3. Запуск сервера

```bash
cd src
poetry run python3 -m main
```

## Запуск проекта через Docker

### 1. Установка зависимостей

```bash
poetry install
```

### 2. Настройка переменных окружения

Создайте файл `.env` в корне проекта и добавьте токен Telegram-бота:

```bash
cp .env.example .env
```

```env
GITHUB_TOKEN=github-token-here
STACKOVERFLOW_TOKEN=stackoverflow-token-here
```

### 3. Сборка приложения

```bash
docker build -t t-academy:scrapper-service -f Dockerfile .
```

### 4. Запуск бота

```bash
docker run --rm --env-file .env t-academy:scrapper-service
```

## Запуск тестов

```bash
make test
```
