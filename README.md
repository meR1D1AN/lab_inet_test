# Lab Inet Test - Backend для лендинга-портфолио

Backend-сервис для лендинга разработчика с REST API, AI-интеграцией, SMTP-уведомлениями, PostgreSQL, Docker и Nginx.

## Требования перед запуском

Без этого проект не заработает полностью (AI и/или БД):

1. **PostgreSQL** - установлен и запущен локально
  *или* поднимается через `docker compose` (сервис `postgres`).
2. **[LM Studio](https://lmstudio.ai/)** - установлен на хост-машине (Windows/macOS/Linux).
3. Модель **[google/gemma-4-e4b](https://lmstudio.ai/models/google/gemma-4-e4b)** - скачана в LM Studio и загружена в Local Server
  (обычно `http://localhost:6980/v1`, нужно ~6GB RAM).

Дополнительно: Python 3.14 + [uv](https://docs.astral.sh/uv/) (для запуска без Docker) или Docker Desktop (для `docker compose`).

В `.env.example` сверху - переменные, которые нужно заполнить; ниже - значения по умолчанию, которые обычно не трогают.

## Стек технологий

- **Backend:** Python 3.14, Django 6, django-modern-rest
- **DTO / сериализация:** msgspec (`MsgspecSerializer`)
- **База данных:** PostgreSQL 16
- **Инфраструктура:** Docker, Docker Compose, Nginx, uv (`ghcr.io/astral-sh/uv:0.11.31-python3.14-trixie-slim`)
- **AI:** LM Studio + [google/gemma-4-e4b](https://lmstudio.ai/models/google/gemma-4-e4b) + rule-based fallback
- **Email:** SMTP через `django.core.mail`



### Почему такой стек

- **Django + django-modern-rest** - типизированные контроллеры, OpenAPI/Swagger из коробки, удобная админка и ORM для PostgreSQL.
- **msgspec** - быстрый JSON и строгие DTO на API-слое (рекомендуемый путь DMR).
- **PostgreSQL** - надёжное хранение заявок, метрик и rate limit без файловых костылей.
- **Docker + Nginx** - воспроизводимый локальный запуск и близкая к VPS схема.
- **LM Studio (OpenAI-compatible)** - бесплатный локальный AI без облачных токенов и с доступом из России; при недоступности модели работает fallback.



## Архитектура

Слоистая структура (как в ТЗ):

```text
Controllers -> Services -> Repositories / Handlers
```

- `Controllers` - HTTP, валидация body через DMR/msgspec, HTTP-статусы, без бизнес-логики
- `Services` - orchestration: rate limit, сохранение, запуск AI/email
- `Repositories` - доступ к PostgreSQL через Django ORM
- `Handlers` - внешние интеграции: SMTP, LM Studio, fallback AI



### Поток обработки `POST /api/contact`

Полный цикл ТЗ сохраняется: **запрос → валидация → бизнес-логика → AI → отправка email**.

Для UX HTTP-ответ отдаётся сразу после приёма заявки:

1. Валидация входных данных (msgspec + доменные правила)
2. Rate limit: 10 запросов/мин по IP и email
3. Сохранение заявки в PostgreSQL (`processing`)
4. Быстрый ответ клиенту (`201`)
5. В фоне: AI (автоответ + тональность + классификация) и письма владельцу/пользователю
6. Обновление статусов в БД (`completed` / `failed`)

Если LM Studio недоступен, сервис не падает: используется rule-based fallback, email всё равно отправляются.

## Быстрый старт (Docker)



### 1. Подготовка окружения

```bash
cp .env.example .env
```

Заполните **верхний блок** в `.env` (SMTP, `OWNER_EMAIL`, данные админа, `DJANGO_SECRET_KEY`).

### 2. Запуск LM Studio (на хосте)

1. Установите [LM Studio](https://lmstudio.ai/)
2. Скачайте и загрузите модель [google/gemma-4-e4b](https://lmstudio.ai/models/google/gemma-4-e4b)
3. Запустите Local Server на порту `6980`

> LM Studio работает **вне Docker**. Контейнер `app` ходит к нему через `host.docker.internal`.  
> Для Gemma 4 в LM Studio можно отключить Thinking, если хотите быстрее получать чистый JSON.



### 3. Запуск стека

```bash
docker compose up --build
```

Сервисы:

- Лендинг и API через Nginx: [http://localhost:8080](http://localhost:8080)
- Swagger: [http://localhost:8080/docs/swagger/](http://localhost:8080/docs/swagger/)
- OpenAPI JSON: [http://localhost:8080/docs/openapi.json](http://localhost:8080/docs/openapi.json)
- Django Admin: [http://localhost:8080/admin/](http://localhost:8080/admin/)

В админке:

- **Обращения** - все заявки с формы, статусы AI и писем
- **Настройки AI** - системный промпт, `temperature`, `max_tokens` (одна запись, можно менять без перезапуска)

Миграции, `collectstatic` и создание суперпользователя (`manage.py csu`) выполняются автоматически при старте контейнера `app`. Если пользователь с таким username уже есть - создание пропускается.

Данные админа берутся из `.env`:

```env
DJANGO_SUPERUSER_USERNAME=admin
DJANGO_SUPERUSER_EMAIL=admin@example.com
DJANGO_SUPERUSER_PASSWORD=change-me-admin
```

При необходимости можно создать/проверить вручную:

```bash
docker compose exec app uv run python manage.py csu
```



## Локальный запуск без Docker



### Предварительные требования

- Установленный и запущенный **PostgreSQL**
- Установленный **[LM Studio](https://lmstudio.ai/)**
- Скачанная модель **[google/gemma-4-e4b](https://lmstudio.ai/models/google/gemma-4-e4b)** + Local Server на `6980`
- Python 3.14 и `uv`

```bash
uv sync
cp .env.example .env
```

Заполните верхний блок `.env`, затем для локального запуска без Docker поправьте:

```env
POSTGRES_HOST=localhost
AI_API_BASE_URL=http://127.0.0.1:6980/v1
LOG_DIR=logs
```

Создайте БД/пользователя PostgreSQL согласно `POSTGRES_*` из `.env` (или используйте уже существующий инстанс).

Запуск:

```bash
cd src
uv run python manage.py migrate
uv run python manage.py collectstatic --noinput
uv run python manage.py csu
uv run python manage.py runserver
```



## Реализация API



### Валидация `POST /api/contact`


| Поле               | Правила                                     |
| ------------------ | ------------------------------------------- |
| `name`             | обязателен, минимум 2 символа               |
| `phone`            | обязателен, формат вроде `+7 900 123-45-67` |
| `email`            | обязателен, корректный email                |
| `comment`          | обязателен, 10-5000 символов                |
| `consent_accepted` | обязателен, должен быть `true`              |


Дополнительно:

- rate limit: **10 запросов/мин** по IP и по email → `429`
- неизвестные/битые JSON body → ошибка валидации DMR



### HTTP-статусы и ошибки


| Код           | Когда                                                           |
| ------------- | --------------------------------------------------------------- |
| `201`         | заявка принята                                                  |
| `200`         | успешный `health` / `metrics`                                   |
| `400`         | доменная валидация / нет согласия                               |
| `429`         | превышен rate limit                                             |
| `404` / `500` | JSON-ошибки API через `build_404_handler` / `build_500_handler` |


Формат ошибки:

```json
{
  "errors": [
    {"message": "Некорректный формат email.", "loc": null}
  ]
}
```



### `POST /api/contact`

**Request:**

```json
{
  "name": "Алексей",
  "phone": "+7 900 123-45-67",
  "email": "client@example.com",
  "comment": "Нужен backend для лендинга с AI-интеграцией.",
  "consent_accepted": true
}
```

**curl:**

```bash
curl -X POST http://localhost:8080/api/contact/ \
  -H "Content-Type: application/json" \
  -d "{\"name\":\"Алексей\",\"phone\":\"+7 900 123-45-67\",\"email\":\"client@example.com\",\"comment\":\"Нужен backend для лендинга с AI-интеграцией.\",\"consent_accepted\":true}"
```

**Успешный ответ (201):**

```json
{
  "id": 1,
  "message": "Обращение успешно принято.",
  "processing_status": "processing",
  "owner_email": {"status": "pending", "error": null},
  "user_email": {"status": "pending", "error": null},
  "ai": {
    "provider": "pending",
    "status": "pending",
    "sentiment": null,
    "classification": null,
    "reply_preview": null,
    "error": null
  }
}
```

AI и email завершаются в фоне; итоговые статусы смотрите в Django Admin / `/api/metrics/`.

### `GET /api/health`

```bash
curl http://localhost:8080/api/health/
```

Пример ответа:

```json
{
  "status": "ok",
  "database": {"status": "ok", "detail": null},
  "ai": {"status": "ok", "detail": "LM Studio доступен"}
}
```

Если модель недоступна, `ai.status` будет `degraded`, сервис при этом продолжает работать через fallback.

### `GET /api/metrics`

```bash
curl http://localhost:8080/api/metrics/
```

Пример ответа:

```json
{
  "total_requests": 3,
  "completed_requests": 2,
  "failed_requests": 0,
  "owner_emails_sent": 2,
  "user_emails_sent": 2,
  "ai_success_count": 1,
  "ai_fallback_count": 1,
  "sentiment_distribution": {"positive": 1, "neutral": 1},
  "classification_distribution": {"technical": 2}
}
```



## Postman

Импортируйте коллекцию:

`postman/contact_api.postman_collection.json`

## AI-интеграция



### Какие инструменты и для чего


| Инструмент              | Назначение                                                                |
| ----------------------- | ------------------------------------------------------------------------- |
| LM Studio + Gemma 4 E4B | генерация автоответа, тональность, классификация обращения                |
| Rule-based fallback     | те же 3 функции, если локальная модель недоступна/вернула невалидный JSON |


Почему LM Studio:

- бесплатно для тестового
- работает локально в России без облачных токенов
- OpenAI-compatible API - легко заменить провайдера через adapter



### Промпт

Системный промпт просит модель вернуть JSON:

```json
{
  "reply_text": "...",
  "sentiment": "positive|neutral|negative",
  "classification": "pricing|cooperation|technical|website|timeline|other"
}
```

Парсер дополнительно вырезает reasoning-блоки Gemma (`<|channel>thought` … `<channel|>`), если Thinking включён.

### Fallback

Если LM Studio недоступен:

- автоответ - шаблон с именем клиента
- тональность - словарь позитивных/негативных маркеров
- классификация - ключевые слова (`backend`, `сайт`, `стоимость`, `срок` и т.д.)

Сервис **не падает**: заявка сохраняется, email отправляются.

## Хранение данных

- **Заявки:** таблица `contact_requests` в PostgreSQL (поля формы, AI-результаты, статусы писем)
- **Rate limiting:** подсчёт заявок за последнюю минуту по IP и email в PostgreSQL
- **Метрики:** агрегации из PostgreSQL (`/api/metrics`)
- **Логи:** `logs/app.log` (текст) и `logs/app.json.log` (структурированный JSON), плюс middleware логирует каждый HTTP-запрос



## Обработка ошибок

- контроллерный `handle_error` для доменных ошибок (`400`, `429`)
- JSON 404/500 для API через `build_404_handler` / `build_500_handler`
- CORS для localhost
- секреты и SMTP только через `.env`



## Структура проекта

```text
src/
  config/                 # Django settings, urls
  apps/
    contact/
      controllers/          # DMR controllers
      services/             # Business logic
      repositories/         # ORM access
      handlers/             # SMTP, AI providers
      middleware/           # Request logging
    site/
      templates/            # Landing (Hero, About, Skills, Projects, Contact)
      static/               # CSS, JS
docker-compose.yml
Dockerfile
nginx/default.conf
postman/contact_api.postman_collection.json
```



## Что сделано с помощью AI

Разработка велась в [Cursor](https://cursor.com/) с использованием **skills**, **rules** и **MCP** (в т.ч. Context7 для документации библиотек).


| Часть                                 | Как                                                                     |
| ------------------------------------- | ----------------------------------------------------------------------- |
| Каркас Django/DMR, слои, Docker/Nginx | сгенерировано по плану                                                  |
| README, Postman, `.env.example`       | сгенерировано, затем отредактировано вручную                            |
| Промпт планирования                   | «backend для лендинга с Django + dmr + LM Studio + Docker + PostgreSQL» |
| Промпт AI-функции                     | JSON с `reply_text` / `sentiment` / `classification`                    |


Что пришлось править вручную:

- доменная валидация и rate limit
- fallback и парсинг reasoning-блоков Gemma
- фоновая обработка AI/email для быстрого UX
- шаблоны лендинга, Swagger «назад на сайт», `manage.py csu`
- SMTP/OWNER_EMAIL и конфиг под Timeweb



## Ручная проверка

1. Откройте [http://localhost:8080](http://localhost:8080) - лендинг
2. Отправьте форму в секции «Связаться»
3. Проверьте ответ API и записи в `/admin/` → **Обращения**; параметры модели - в **Настройки AI**
4. Проверьте `GET /api/health/` и `GET /api/metrics/`
5. Остановите LM Studio и убедитесь, что fallback работает
6. Проверьте логи в `logs/app.log` и `logs/app.json.log`



## Публичный доступ через ngrok (для сдачи / демо)

**Перед проверкой публичной ссылки напишите в Telegram [@mered1an](https://t.me/mered1an)** - нужно заранее запустить Docker, LM Studio и ngrok. Без этого ссылка будет недоступна.

Публичные ссылки:

- сайт: [https://unsubmersible-louise-bewhiskered.ngrok-free.dev/](https://unsubmersible-louise-bewhiskered.ngrok-free.dev/)
- API: [https://unsubmersible-louise-bewhiskered.ngrok-free.dev/api/contact](https://unsubmersible-louise-bewhiskered.ngrok-free.dev/api/contact)
- Swagger: [https://unsubmersible-louise-bewhiskered.ngrok-free.dev/docs/swagger/](https://unsubmersible-louise-bewhiskered.ngrok-free.dev/docs/swagger/)

Сервис доступен только пока запущены Docker, LM Studio и ngrok.
