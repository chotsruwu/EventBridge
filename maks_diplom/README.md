# EventBridge

## О проекте

**EventBridge** — веб-сервис городской афиши: каталог событий, роли «участник» и «организатор», запись на мероприятия, экспорт в календарь (`.ics`), выгрузка списка гостей для организатора.

**Возможности:**

- регистрация как **участник** (`attendee`) — просмотр событий, запись, раздел «Мои записи»;
- регистрация как **организатор** (`organizer`) — организации, создание и редактирование событий, CSV со списком записавшихся;
- каталог с **фильтрами** (поиск, категория, дата, организация);
- **JWT** в `httpOnly` cookie, разграничение доступа к API и HTML-страницам;
- **Электронная почта** — уведомления при настроенном сервисе отправки.

Архитектура: монолитный **backend** (FastAPI отдаёт и HTML-шаблоны, и JSON API) + статика и шаблоны во **frontend** (Jinja2, CSS, без React/Vue).

---

## Стек технологий

### Backend

| Технология | Назначение |
|------------|------------|
| **Python 3.12** | язык (в Docker-образе задан явно) |
| **FastAPI** 0.115 | HTTP API, валидация запросов, OpenAPI (`/docs`, `/redoc`) |
| **Uvicorn** | ASGI-сервер |
| **Starlette** | под капотом FastAPI (статика, middleware) |
| **SQLAlchemy** 2.0 | ORM, модели таблиц |
| **Pydantic** / **pydantic-settings** | схемы данных и настройки из `.env` |
| **psycopg2** | драйвер **PostgreSQL** |
| **PyJWT** | выпуск и проверка JWT |
| **passlib + bcrypt** | хеширование паролей |
| **Jinja2** | рендер HTML-страниц |
| **pytest**, **httpx** | автотесты |

### База данных

| Параметр | Значение |
|----------|----------|
| **СУБД** | **PostgreSQL** |
| **Версия в Docker** | 16 (образ `postgres:16-alpine`) |
| **Имя БД** | `eventbridge` |
| **Пользователь / пароль** (compose) | `eventbridge` / `eventbridge` |
| **Строка подключения** (пример) | `postgresql://eventbridge:eventbridge@localhost:5432/eventbridge` |

Схема создаётся при старте приложения. При первом запуске в пустую таблицу категорий добавляются базовые записи из `bootstrap.py` (музыка, образование, искусство, бизнес).

**Таблицы** (см. `backend/app/models.py`):

| Таблица | Описание |
|---------|----------|
| `users` | пользователи: email, username, password_hash, роль (`attendee` / `organizer`) |
| `organizations` | организации организатора |
| `categories` | категории событий |
| `events` | события (slug, описание, время, место, связи с категорией и организацией) |
| `event_registrations` | записи участников на события; уникальность пары `(event_id, user_id)` |

Данные PostgreSQL в Docker хранятся в **именованном томе** `pgdata` (`docker-compose.yml`).

### Frontend

- **HTML** (шаблоны **Jinja2** в `frontend/templates`);
- **CSS** — адаптивная вёрстка (`frontend/static/css/main.css`);
- **JavaScript** без сборщика — отдельные скрипты по страницам (`frontend/static/js/*.js`).

### Инфраструктура

- **Docker Compose** — PostgreSQL, приложение и сервис просмотра почты на `http://localhost:8025`.

---

## Структура репозитория

- `backend/app/main.py` — точка входа FastAPI, middleware, раздача `/static`.
- `backend/app/paths.py` — пути к `frontend` (локально и в Docker).
- `backend/app/config.py` — настройки из переменных окружения / `.env`.
- `backend/app/database.py` — движок SQLAlchemy, сессии.
- `backend/app/models.py` — модели таблиц.
- `backend/app/schemas.py` — Pydantic-схемы.
- `backend/app/bootstrap.py` — начальные категории.
- `backend/app/routers/` — API и HTML-маршруты.
- `backend/tests/` — тесты **pytest**.
- `frontend/templates/` — Jinja2-страницы.
- `frontend/static/` — CSS, JS, изображения.
- `backend/Dockerfile` — образ приложения.
- `docker-compose.yml` — оркестрация сервисов.

---

## Требования

- **Docker** и **Docker Compose** (рекомендуемый способ), или
- **Python 3.12+**, **PostgreSQL** и зависимости из `backend/requirements.txt`.

---

## Быстрый запуск

### Вариант A: Docker (рекомендуется)

Из **корня** репозитория:

```bash
docker compose up --build
```

После запуска:

- сайт и API: [http://localhost:8000](http://localhost:8000)
- просмотр исходящих писем: [http://localhost:8025](http://localhost:8025)

### Вариант B: локально без Docker

1. Установить PostgreSQL, создать БД `eventbridge`.
2. Создать `backend/.env` и указать `DATABASE_URL` (см. ниже).
3. Установить зависимости:

```bash
cd backend
pip install -r requirements.txt
```

4. Запустить сервер:

```bash
uvicorn app.main:app --reload
```

---

## Переменные окружения

Файл `backend/.env` (опционально; значения по умолчанию смотри в `backend/app/config.py`):

| Переменная | Описание |
|------------|----------|
| `DATABASE_URL` | строка подключения PostgreSQL |
| `SECRET_KEY` | секрет приложения |
| `JWT_SECRET_KEY` | секрет для подписи JWT |
| `JWT_EXPIRE_MINUTES` | срок жизни токена |
| `COOKIE_SECURE` | флаг Secure для cookie |
| `DEBUG` | режим отладки FastAPI |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` | отправка почты |
| `MAIL_FROM` | адрес «от кого» |

В **Docker Compose** для приложения уже заданы переменные подключения к БД и почте.

---

## Сброс базы данных (чистая БД)

Удалить том PostgreSQL и поднять заново:

```bash
docker compose down -v
docker compose up --build
```

После этого таблицы пересоздадутся; снова появятся только **стартовые категории** из `bootstrap.py`.

---

## Роли пользователей и доступ

В проекте две роли:

- **`attendee`** (участник) — события, запись, «Мои записи».
- **`organizer`** (организатор) — организации и свои мероприятия.

Авторизация:

- при `register` / `login` выдаётся **JWT**;
- токен устанавливается в **cookie** (удобно для браузера);
- зависимости вроде `require_attendee` / `require_organizer` защищают эндпоинты;
- **middleware** перенаправляет неавторизованных с закрытых HTML-страниц на `/register`.

---

## Как работает проект (простыми словами)

Цепочка запроса:

1. Пользователь открывает страницу (например, `/events`).
2. Сервер отдаёт HTML из `frontend/templates`.
3. Подключён JS страницы (например, `events.js`).
4. JS запрашивает API (`GET /api/events` и др.).
5. Роут валидирует данные, проверяет права, обращается к БД через SQLAlchemy, отвечает JSON (Pydantic).
6. JS обновляет DOM (карточки, формы).

Идея: HTML — каркас, CSS — вид и адаптив, JS — интерактив, FastAPI — данные и бизнес-логика.

---

## Frontend: страницы и скрипты

Базовый шаблон:

- `frontend/templates/base.html` — layout, meta/OpenGraph, `main.css`, `main.js`.

Основные JS:

- `main.js` — мобильное меню;
- `events.js` — каталог: категории, фильтры, `GET /api/events`;
- `home.js` — главная, модалка, детали, запись, `.ics`;
- `event_detail.js` — карточка события, копирование ссылки, Telegram;
- `auth_register.js`, `auth_login.js` — регистрация и вход;
- `organization_new.js` — новая организация;
- `cabinet.js` — кабинет организатора, CRUD событий, CSV гостей;
- `my.js` — «Мои записи» участника.

Вёрстка: семантика (`header`, `nav`, `main`, …), media queries, учёт узкой ширины (~320px).

---

## База данных: связи и ограничения

- Организация принадлежит **организатору** (`users`).
- Событие привязано к **категории** и **организации**.
- **Регистрация** связывает пользователя и событие; повторная запись на то же событие исключена (`UniqueConstraint`).

---

## Полный список API

Базовый URL: `http://localhost:8000`

### Auth (`/api/auth`)

- `POST /api/auth/register/attendee` — участник; тело: `email`, `username`, `password`; ответ: профиль + `access_token`.
- `POST /api/auth/register/organizer` — организатор; то же тело.
- `POST /api/auth/login` — вход; тело: `email`, `password`.
- `POST /api/auth/logout` — выход, очистка cookie.
- `GET /api/auth/me` — текущий пользователь или `null`.

### Categories (`/api/categories`)

- `GET /api/categories` — список категорий.

### Organizations (`/api/organizations`) — только organizer

- `GET /api/organizations/mine` — мои организации.
- `POST /api/organizations` — создание; тело: `name`, опционально `slug`, `description`.

### Events (`/api/events`)

- `GET /api/events` — список; query: `q`, `category_slug`, `from_date`, `organization_id`, `limit`.
- `GET /api/events/{slug}` — детали по slug.
- `GET /api/events/ical/{slug}` — `.ics` (нужна авторизация).
- `POST /api/events/{slug}/register` — запись (**attendee**).
- `POST /api/events` — создать событие (**organizer**).
- `PATCH /api/events/by-id/{event_id}` — правка своего события (**organizer**).
- `DELETE /api/events/by-id/{event_id}` — удалить своё событие (**organizer**).
- `GET /api/events/by-id/{event_id}/registrations?format=json|csv` — гости (**organizer**).

### Me (`/api/me`)

- `GET /api/me/registrations` — мои записи.

---

## HTML-страницы (не API)

- `/` — главная;
- `/events` — каталог;
- `/events/{slug}` — событие;
- `/about`, `/contacts` — о проекте и контакты;
- `/register`, `/login`;
- `/organization/new` — организация (организатор);
- `/cabinet` — кабинет организатора;
- `/my` — мои записи.

---

## Примеры curl

Регистрация участника:

```bash
curl -X POST http://localhost:8000/api/auth/register/attendee \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"user1@example.com\",\"username\":\"user1\",\"password\":\"password123\"}"
```

Вход:

```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"user1@example.com\",\"password\":\"password123\"}"
```

Категории:

```bash
curl http://localhost:8000/api/categories
```

События с фильтром:

```bash
curl "http://localhost:8000/api/events?q=концерт&limit=10"
```

---

## Тестирование

```bash
cd backend
pytest
```

Покрываются основные сценарии API и работа приложения.

---

## В двух словах

1. Отдельные **frontend**-ресурсы и **backend** с понятной структурой.
2. Адаптивная вёрстка и сценарии на **Vanilla JS**.
3. Роли пользователей, события, записи, выгрузка списков гостей.
4. **PostgreSQL** и **SQLAlchemy 2**.
5. Документация API (**Swagger** / **ReDoc**), тесты **pytest**, запуск через **Docker Compose**.
6. SEO meta/OpenGraph и шаблоны писем.

---

## Полезные ссылки после запуска

- [http://localhost:8000](http://localhost:8000) — сайт
- [http://localhost:8000/docs](http://localhost:8000/docs) — Swagger UI
- [http://localhost:8000/redoc](http://localhost:8000/redoc) — ReDoc
- [http://localhost:8025](http://localhost:8025) — исходящая почта (Docker)
