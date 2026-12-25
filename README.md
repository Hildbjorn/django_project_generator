# Django Project Generator

Интерактивный генератор готового Django-проекта: создаёт `env/`,
устанавливает зависимости, выполняет `django-admin startproject`,
накладывает шаблон из `scaffold/`, создаёт `.env`, применяет миграции,
создаёт суперпользователя и запускает `runserver` с открытием браузера.

Генератор написан только на стандартной библиотеке Python и поставляется
как один кроссплатформенный файл `cdp.pyz` для Linux, macOS и Windows.

## Требования

- Python **3.11+** (для Django 6.x — **3.12+**).
- Linux, macOS или Windows.
- Доступ к PyPI для установки зависимостей проекта.
- На Debian/Ubuntu может понадобиться `python3-venv`.

`cdp.pyz` — не автономный бинарник: Python должен быть установлен.

## Скачать

Для первого запуска достаточно одного файла.

| Что скачать | Куда | Зачем |
|---|---|---|
| [`cdp.pyz`](https://github.com/Hildbjorn/django_project_generator/raw/main/dist/cdp.pyz) | пустая папка будущего проекта | сам генератор |
| [`start.bat`](https://github.com/Hildbjorn/django_project_generator/raw/main/dist/start.bat) | рядом с `cdp.pyz` (Windows) | необязательный запуск в один клик |
| [`start.sh`](https://github.com/Hildbjorn/django_project_generator/raw/main/dist/start.sh) | рядом с `cdp.pyz` (Linux/macOS) | необязательный запуск в один клик |

Весь репозиторий целиком:
[Download ZIP](https://github.com/Hildbjorn/django_project_generator/archive/refs/heads/main.zip)
или `git clone https://github.com/Hildbjorn/django_project_generator.git`.
В этом случае `cdp.pyz` лежит в `dist/`, а исходники — в корне.

## Быстрый старт

1. Скачайте `cdp.pyz` в пустую папку проекта.
2. Откройте терминал в этой папке.
3. Запустите генератор.

   Windows (PowerShell или cmd):

   ```powershell
   py cdp.pyz
   ```

   Linux / macOS:

   ```bash
   python3 cdp.pyz
   ```

4. Ответьте на вопросы мастера: имя проекта, версия Django, состав проекта
   (пресет или ручной выбор), режим авторизации, данные
   суперпользователя и пароль.
5. После генерации запустится `runserver` и откроется
   `http://127.0.0.1:8000/`. Остановка — `Ctrl+C`.

Проект создаётся в текущей папке. Другой каталог можно указать флагом:

Windows:

```powershell
py cdp.pyz --target C:\projects\mysite
```

Linux / macOS:

```bash
python3 cdp.pyz --target ~/projects/mysite
```

Без автозапуска сервера:

```bash
python3 cdp.pyz --no-runserver
```

## Запуск из исходников

Скопируйте `create_project.py`, `virtualenv.pyz` и папку `scaffold/`
в пустую папку проекта (необязательно — `create-env.sh`) и выполните:

```bash
python3.12 create_project.py
```

Или клонируйте репозиторий и запускайте оттуда:

```bash
git clone https://github.com/Hildbjorn/django_project_generator.git
cd django_project_generator
python3 create_project.py --target ~/projects/mysite
```

## Параметры

| Флаг | Назначение |
|---|---|
| `--target DIR` | каталог для нового проекта (по умолчанию текущий) |
| `--port PORT` | порт `runserver` (по умолчанию 8000) |
| `--no-runserver` | не запускать сервер после генерации |
| `--no-browser` | не открывать браузер |
| `--plain`, `--no-color` | без цветов, рамок и анимации |
| `-v`, `--verbose` | показывать команды и полный вывод |
| `--self-test` | проверить встроенные ресурсы и выйти |
| `--preset NAME` | состав проекта: `plain` (чистый Django), `minimal`, `standard` (по умолчанию), `chartjs`, `full` |
| `--api`, `--no-api` | включить или выключить DRF API |
| `--chartjs`, `--no-chartjs` | включить или выключить локальный Chart.js |
| `--tests`, `--no-tests` | включить или выключить smoke-тесты |
| `--ruff`, `--no-ruff` | включить или выключить конфиг ruff |
| `--auth MODE` | режим авторизации: `custom` (по умолчанию) или `standard` |
| `--version` | показать версию |
| `-h`, `--help` | справка |

## Состав проекта

Пресеты с лендингом используют общую базу: Django, приложение
пользователей, вход, регистрация, сброс пароля, капча, локальные
Bootstrap/HTMX/шрифты, SCSS и лендинг на главной. Пресет `plain`
собирается отдельно — без всего перечисленного.

| Пресет | Что создаётся |
|---|---|
| `plain` | только Django, `django.contrib.admin` и страница-заглушка; без сторонних пакетов, Bootstrap, HTMX, SCSS, капчи и авторизации |
| `minimal` | база с лендингом, без дополнительных компонентов |
| `standard` (по умолчанию) | база + DRF API: `/api/health/` и `/api/me/` |
| `chartjs` | база + DRF API + локальный Chart.js и раздел с графиком |
| `full` | база + DRF API + Chart.js + smoke-тесты + `ruff.toml` |

Пресет `plain` несовместим с дополнительными компонентами: `--api`,
`--chartjs`, `--tests`, `--ruff` для него завершатся ошибкой, а `--auth`
игнорируется. Это сделано намеренно — «чистый Django» не должен
обрастать зависимостями.

Режим авторизации — отдельная, независимая от пресета ось:

| Режим | Что создаётся |
|---|---|
| `custom` (по умолчанию) | приложение `users` с моделью `Profile`: вход по e-mail, подтверждение почты, аватар, компания, телефон, список пользователей |
| `standard` | приложение `accounts` на стандартной модели `django.contrib.auth.User`: вход по `username`, регистрация, капча, профиль (`username`, e-mail, имя, фамилия), сброс пароля |

В обоих режимах набор URL одинаковый (`/account/login/`, `/account/signup/`,
`/account/profile/`, сброс пароля), поэтому шаблоны общие.

Режим выбирается до ввода данных суперпользователя, поэтому мастер
спрашивает именно тот логин, которым потом можно войти: в `custom` — e-mail,
в `standard` и `plain` — `username` (по умолчанию `admin`) и e-mail для писем.

```bash
py cdp.pyz --preset plain
py cdp.pyz --preset full
py cdp.pyz --preset chartjs
py cdp.pyz --preset minimal --api --chartjs
py cdp.pyz --no-ruff
py cdp.pyz --auth standard
py cdp.pyz --preset minimal --auth standard
```

Если указан `--preset`, `--auth` или любой переключатель, вопрос о составе
не задаётся — удобно для скриптов и CI. Лендинг и `README.md`
в новом проекте показывают только то, что реально включено.

## Что создаётся

```text
<целевой каталог>/
├── requirements.txt
├── README.md
├── .gitignore
├── env/                  # виртуальное окружение
└── src/
    ├── manage.py
    ├── .env
    ├── <project_name>/   # настройки
    ├── common/
    ├── users/            # режим --auth custom (по умолчанию)
    ├── accounts/         # режим --auth standard
    ├── home/
    ├── api/              # REST API (пресеты standard, chartjs, full)
    ├── templates/
    ├── static/           # в т.ч. chartjs/ при фиче Chart.js
    ├── media/
    ├── locale/
    └── db.sqlite3
```

В пресете `plain` структура заметно короче: `manage.py`, пакет настроек,
`templates/home.html` и `db.sqlite3` — без `common/`, `home/`, `static/`
и приложений авторизации.

Главная страница — готовый лендинг с разделами «О шаблоне», «Стек
технологий» и (при включённом Chart.js) «Скорость запуска»: навигация
с выпадающим меню, секции в высоту экрана, адаптивная вёрстка Bootstrap 5
и отдельный подвал со ссылками.

## Документация

- [docs/USAGE.md](docs/USAGE.md) — шаги генерации, версии Django,
  scaffold, `.env`, SCSS и зависимости.
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) — типичные ошибки
  и решения.
- [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) — устройство `.pyz`, сборка,
  проверка и обновление.
- [docs/ASP.NET_SPEC.md](docs/ASP.NET_SPEC.md) — ТЗ и план отдельного
  генератора для ASP.NET Core (`apg`); на текущий `.pyz` не влияет.
