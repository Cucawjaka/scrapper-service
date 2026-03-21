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

## Запуск тестов

```bash
make test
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