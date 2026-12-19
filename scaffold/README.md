# __SITE_NAME__

Проект на Django, созданный генератором `cdp.pyz`.

## Быстрый старт

```bash
# Windows
env\Scripts\activate
# Linux / macOS
source env/bin/activate

cd src
python manage.py runserver
```

Сайт: <http://127.0.0.1:8000/>, админ-панель: <http://127.0.0.1:8000/admin/>.

## Что внутри

- Django с настройками в `src/__PROJECT_NAME__/settings.py`;
<!-- # feature:auth_custom -->
- кастомная модель пользователя `users.Profile` с входом по e-mail;
- регистрация с подтверждением почты и капчей;
- профиль, аватар, сброс пароля, список пользователей для суперпользователя;
<!-- # /feature:auth_custom -->
<!-- # feature:auth_standard -->
- стандартная модель `django.contrib.auth.User` с входом по username;
- регистрация с капчей, страница профиля и сброс пароля;
<!-- # /feature:auth_standard -->
- лендинг на главной странице;
- Bootstrap 5, Bootstrap Icons, HTMX и шрифты лежат локально в `static/`;
- стили собираются из SCSS в `src/static/css/main.css`.

<!-- # feature:chartjs -->
## Графики

Chart.js лежит локально в `src/static/chartjs/chart.umd.min.js` и подключён
в `templates/layout/base.html`. На главной странице есть раздел
«Скорость запуска» с диаграммой: шапка меню «Стек технологий» ведёт на
якорь `#chartjs`.

Данные и настройки графика — в `src/static/js/chartjs-init.js`,
стили раздела — в `src/static/css/chartjs.css`. Сетевые запросы
к CDN не выполняются.

<!-- # /feature:chartjs -->
<!-- # feature:api -->
## API

- `GET /api/health/` — проверка доступности, без авторизации;
- `GET /api/me/` — профиль текущего пользователя, требуется вход.

Оба эндпоинта возвращают JSON. Стили ответа задаются в `REST_FRAMEWORK`
в настройках.

<!-- # /feature:api -->
<!-- # feature:tests -->
## Тесты

```bash
cd src
python manage.py test
```

Проверяются главная страница, вход, регистрация, профиль
и эндпоинты API.

<!-- # /feature:tests -->
<!-- # feature:ruff -->
## Линтер

```bash
python -m pip install ruff
ruff check .
ruff format .
```

Правила лежат в `ruff.toml` в корне проекта.

<!-- # /feature:ruff -->
## Настройки

Параметры окружения читаются из `src/.env` (создан генератором):

- `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`;
- `DATABASE_NAME` для SQLite или блок `DB_*` для PostgreSQL;
- `SITE_NAME`, `SITE_DESCRIPTION`;
- `EMAIL_*` для отправки писем.

В режиме отладки письма печатаются в консоль. Для production укажите
SMTP-параметры и `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`.

## Структура

```text
src/
├── manage.py
├── __PROJECT_NAME__/    # настройки и маршруты
├── common/              # утилиты
<!-- # feature:auth_custom -->
├── users/               # пользователи и авторизация
<!-- # /feature:auth_custom -->
<!-- # feature:auth_standard -->
├── accounts/            # вход, регистрация и профиль
<!-- # /feature:auth_standard -->
├── home/                # главная страница
<!-- # feature:api -->
├── api/                 # REST API
<!-- # /feature:api -->
├── templates/           # общие шаблоны
├── static/              # CSS, JS, шрифты, изображения
├── locale/              # переводы
└── media/               # загруженные файлы
```

## Полезные команды

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py collectstatic
```
