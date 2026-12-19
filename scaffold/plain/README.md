# __SITE_NAME__

Проект на Django, созданный генератором `cdp.pyz`.

Это режим «Чистый Django»: только Django, `django.contrib.admin`
и одна страница-заглушка. Никаких сторонних пакетов, Bootstrap, HTMX,
SCSS и кастомной авторизации.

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
- `django.contrib.admin` и стандартная модель `django.contrib.auth.User`;
- одна страница-заглушка `templates/home.html`;
- `python-dotenv` для чтения `src/.env`.

## Настройки

Параметры окружения читаются из `src/.env` (создан генератором):

- `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`;
- `DATABASE_NAME` для SQLite или блок `DB_*` для PostgreSQL;
- `SITE_NAME`, `SITE_DESCRIPTION`.

## Структура

```text
src/
├── manage.py
├── __PROJECT_NAME__/    # настройки, маршруты и стартовая страница
├── templates/           # HTML-шаблоны
└── db.sqlite3
```

## Полезные команды

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py collectstatic
```
