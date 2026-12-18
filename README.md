# create_django_project

Интерактивный генератор универсальной заготовки Django-проекта.

Скрипт `create_project.py` создаёт виртуальное окружение, устанавливает
зависимости, выполняет `django-admin startproject`, накладывает кастомные
файлы из `scaffold/`, создаёт `.env`, применяет миграции и создаёт
суперпользователя. В конце он запускает `runserver` и открывает браузер
на локальном адресе проекта.

Генератор написан только на стандартной библиотеке Python и не требует
установки собственных зависимостей. Его можно запускать из исходников
или собрать в **один кроссплатформенный `.pyz`-файл** — один и тот же
файл работает на Linux, macOS и Windows.

---

## Требования

- Python **3.11+**.
- Для Django 6.x — Python **3.12+**.
- Linux, macOS или Windows.
- На Debian/Ubuntu может потребоваться пакет `python3-venv`
  (например, `sudo apt install python3.12-venv`).
- Доступ к PyPI для установки зависимостей генерируемого проекта.

Минимальная версия Python обусловлена зависимостями:
`django-bootstrap5` 26.4, `django-widget-tweaks` 1.6 и Pillow 13 требуют
Python 3.11+.

`.pyz`-файл не является автономным бинарником: для его запуска всё равно
нужен Python 3.11+.

Если `python -m venv` в системе не работает (нет `ensurepip`/`python3-venv`),
генератор автоматически использует прилагаемый `virtualenv.pyz`:

- в исходниках `virtualenv.pyz` лежит рядом с `create_project.py`;
- в едином `.pyz` он уже встроен и распаковывается во временный каталог
  только при необходимости.

`create-env.sh` — необязательный ручной помощник для Linux/macOS в режиме
исходников. В едином `.pyz` он не нужен: резервное создание `env/` уже
встроено в Python-код.

Активировать `env/` вручную не требуется. Скрипт вызывает
`env/bin/python` (или `env\Scripts\python.exe`) напрямую, а для дочерних
команд выставляет `VIRTUAL_ENV` и добавляет каталог окружения в `PATH`.
Поэтому зависимости ставятся и `manage.py` выполняется именно в `env/`.

---

## Состав репозитория

```text
create_django_project/
├── create_project.py      # интерактивный генератор (исходный режим)
├── build_single_file.py   # сборка единого .pyz
├── cdp_logo.png           # исходник логотипа
├── virtualenv.pyz         # резервный способ создания env (zipapp virtualenv)
├── create-env.sh          # ручной запуск virtualenv.pyz (Linux/macOS)
├── scaffold/
│   ├── requirements.txt   # зависимости генерируемого проекта
│   ├── .gitignore         # копируется в корень нового проекта
│   └── src/               # файлы, накладываемые на startproject
│       ├── .env.example
│       ├── project_package/
│       ├── common/
│       ├── users/
│       ├── home/
│       ├── templates/
│       └── static/
├── dist/                  # создаётся сборщиком
│   └── cdp.pyz
└── README.md
```

---

## Быстрый старт из исходников

1. Скопируйте `create_project.py`, `virtualenv.pyz`, `create-env.sh`
   и папку `scaffold/` в пустой каталог будущего проекта.
2. Запустите скрипт:

```bash
python3.12 create_project.py
```

На Python 3.11 доступен только Django 5.2 LTS:

```bash
python3.11 create_project.py
```

3. Ответьте на вопросы:
   - имя проекта;
   - версия Django (если доступно несколько вариантов);
   - e-mail и пароль суперпользователя;
   - подтверждение создания.
4. После успешной генерации скрипт предложит удалить `scaffold/`.
   Файлы `virtualenv.pyz` и `create-env.sh` после создания `env/` больше
   не нужны — их тоже можно удалить.
5. Запускается `manage.py runserver` и открывается браузер на
   `http://127.0.0.1:8000/`. Сервер работает в текущем терминале:
   `Ctrl+C` останавливает его.

Автозапуск можно отключить:

```bash
python3.12 create_project.py --no-runserver
python3.12 create_project.py --no-browser
python3.12 create_project.py --port 8080
```

По умолчанию проект создаётся в текущем каталоге. Каталог можно указать
явно:

```bash
python3.12 create_project.py --target /path/to/new/project
```

В режиме исходников `scaffold/` и `virtualenv.pyz` ищутся рядом
с `create_project.py`, поэтому запускать генератор можно из любого
каталога. Не запускайте его внутри самого репозитория генератора без
`--target`, иначе `src/` появится рядом с исходниками.

---

## Быстрый старт с единым `.pyz`

Один файл собирается из текущих исходников:

```bash
python3 build_single_file.py
```

Результат: `dist/cdp.pyz` (~6.9 МиБ). Внутри уже есть
`scaffold`, `virtualenv.pyz` и `README.md`; рядом ничего не нужно.

Запуск:

```bash
# Linux / macOS
chmod +x cdp.pyz
./cdp.pyz --target /path/to/new/project

# или через интерпретатор
python3 cdp.pyz --target /path/to/new/project

# Windows
py cdp.pyz --target C:\path\to\new\project
```

Без `--target` проект создаётся в текущем каталоге. После генерации
`runserver` запускается автоматически, а браузер открывается на
`http://127.0.0.1:8000/`. Полезные флаги:

```bash
python3 cdp.pyz --help
python3 cdp.pyz --version
python3 cdp.pyz --self-test
python3 cdp.pyz --no-runserver
python3 cdp.pyz --no-browser
python3 cdp.pyz --port 8080
```

`--self-test` проверяет целостность встроенных ресурсов и ничего не
создаёт. `.pyz` не является самостоятельным бинарником: на целевой
машине должен быть Python 3.11+.

### Устройство `.pyz`

- `build_single_file.py` копирует `create_project.py` как `__main__.py`,
  добавляет `scaffold/`, `virtualenv.pyz` и `README.md`.
- При запуске `scaffold` распаковывается во временный каталог, после чего
  работает обычная логика генерации.
- `virtualenv.pyz` запускается только если `python -m venv` не сработал.
- Временный каталог удаляется автоматически при выходе.
- Сборка и запуск используют только стандартную библиотеку Python и
  одинаково работают на Linux, macOS и Windows.
- Для Windows запускайте `py cdp.pyz`; shebang
  используется только на Unix-системах.

---

## Выбор версии Django

Скрипт автоматически определяет доступные версии по версии Python.

| Python | Доступные варианты |
|---|---|
| < 3.11 | Ошибка, генерация невозможна |
| 3.11 | Django 5.2.20 LTS |
| 3.12–3.13 | Django 6.1.4 (по умолчанию), 6.0.11 LTS, 5.2.20 LTS |
| 3.14 | Django 6.1.4 (по умолчанию), 6.0.11 LTS |
| > 3.14 | Предупреждение, Django 6.1.4 или 6.0.11 LTS |

Django 5.2 LTS не предлагается на Python 3.14, так как официально не
поддерживает его.

---

## Что делает create_project.py

1. Разбирает флаги `--target`, `--port`, `--self-test`, `--no-runserver`,
   `--no-browser`, `--version`.
2. Проверяет версию Python и наличие `scaffold/` (в исходниках или внутри
   `.pyz`).
3. Определяет целевой каталог: `--target` или текущий каталог. Создаёт
   его при необходимости.
4. Проверяет, что `src/` ещё не существует.
5. Предупреждает, если целевой каталог похож на исходный
   проект-шаблон (`public_html`, `archive`, `.planning`).
6. Запрашивает имя проекта.
   - По умолчанию берётся имя текущего каталога.
   - Кириллица транслитерируется.
   - Результат приводится к `snake_case`.
   - Имя проверяется как корректный Python-идентификатор.
   - Запрещены имена, конфликтующие с приложениями и служебными папками
     (`users`, `home`, `common`, `src`, `env`, `static`, `templates` и т.п.).
7. Запрашивает e-mail и пароль суперпользователя.
   - Пароль вводится скрыто и повторяется дважды.
   - Минимальная длина — 8 символов.
   - Дополнительно пароль проверяется валидаторами Django.
8. Создаёт виртуальное окружение `env/`.
   - Сначала пробует `python -m venv env`.
   - Если это не удалось (нет `ensurepip`/`python3-venv`) или в созданном
     окружении нет `pip`, автоматически запускает прилагаемый
     `virtualenv.pyz`: `python virtualenv.pyz env`.
   - В едином `.pyz` `virtualenv.pyz` распаковывается во временный каталог
     только при необходимости, а затем временный каталог удаляется.
   - Если `env/` уже существует и содержит рабочий `pip`, скрипт
     предложит использовать его повторно.
   - Если `env/` существует, но не работает, скрипт предложит пересоздать
     его (с тем же резервным способом).
   - Активация не требуется: скрипт вызывает `env/bin/python`
     (`env\Scripts\python.exe`) напрямую и выставляет `VIRTUAL_ENV`/`PATH`
     для дочерних команд.
9. Записывает `requirements.txt` в корень проекта с выбранной версией
   Django.
10. Устанавливает зависимости командой:
    `env/bin/python -m pip install -r requirements.txt`.
11. Создаёт `src/` и выполняет в нём:
    `django-admin startproject <project_name> .`.
12. Копирует содержимое `scaffold/src/` в `src/`.
    - `scaffold/src/project_package/` копируется как `src/<project_name>/`.
    - Остальные приложения, шаблоны и статика копируются как есть.
13. Подставляет `__PROJECT_NAME__` и `__SITE_NAME__` во все текстовые файлы.
14. Создаёт `src/.env` на основе `.env.example`.
    - Генерирует новый `SECRET_KEY`.
    - Подставляет название сайта.
15. Выполняет:
    - `manage.py makemigrations users --noinput`
    - `manage.py migrate --noinput`
    - `manage.py createsuperuser --noinput`
    - `manage.py check`
16. В режиме исходников спрашивает, удалить ли `scaffold/` после успеха.
    В режиме `.pyz` ничего не удаляет: временные ресурсы чистятся
    автоматически.
17. Печатает итоговую инструкцию запуска.
18. Если не указан `--no-runserver`, запускает
    `manage.py runserver 127.0.0.1:<port>` и после готовности сервера
    открывает браузер на `http://127.0.0.1:<port>/`.
    - `--port` меняет порт (по умолчанию 8000).
    - `--no-browser` запускает сервер без открытия браузера.
    - `Ctrl+C` останавливает сервер.

---

## Структура сгенерированного проекта

```text
<целевой каталог>/
├── requirements.txt
├── .gitignore
├── env/                      # виртуальное окружение
└── src/
    ├── manage.py
    ├── .env                  # создаётся скриптом
    ├── .env.example
    ├── <project_name>/       # пакет настроек
    │   ├── settings.py
    │   ├── urls.py
    │   ├── views.py
    │   ├── asgi.py           # создаёт startproject
    │   ├── wsgi.py           # создаёт startproject
    │   └── test_settings.py
    ├── common/
    ├── users/
    ├── home/
    ├── templates/
    ├── static/
    ├── media/
    ├── locale/
    └── db.sqlite3            # после migrate
```

В режиме исходников рядом также находятся `create_project.py`, `scaffold/`
и `virtualenv.pyz`; в режиме `.pyz` — сам `cdp.pyz`.
После генерации их можно удалить.

`src/` — это аналог бывшей папки `public_html`. Пакет настроек называется
так, как пользователь назвал проект.

---

## Что входит в scaffold

### project_package

- `settings.py` — универсальные настройки:
  - загрузка `.env` из `src/.env`;
  - SQLite по умолчанию и возможность переключения на PostgreSQL;
  - кастомная модель пользователя `users.Profile`;
  - Bootstrap 5, HTMX, django-widget-tweaks, django-simple-captcha;
  - статика, медиа, локализация;
  - настройки email;
  - `SITE_NAME` и `SITE_DESCRIPTION`.
- `urls.py` — admin, главная, аккаунты, captcha, обновление сообщений.
- `views.py` — обработчик 404 и HTMX-блок сообщений.
- `test_settings.py` — отдельная SQLite-база для тестов.

### common

Только универсальные утилиты:

- `context_processors.py` — `site_name` и `site_description`;
- `admin_utils.py` — изображения и даты в админ-панели;
- `templatetags/common_tags.py` — шаблонные фильтры и теги;
- `utils/dates.py` — работа с датами через `zoneinfo`;
- `utils/files.py` — пути загрузки и обработка изображений через Pillow;
- `utils/text.py` — текст, телефоны, slug, склонения;
- `utils/communications.py` — отправка email.

Доменные утилиты (`ai_*`, `financial`, `methodology_context`,
`progress_tags`) не включены.

### users

Универсальное приложение пользователей:

- кастомная модель `Profile` с авторизацией по e-mail;
- поля профиля, аватар, компания, должность, телефон;
- регистрация с подтверждением e-mail;
- капча при регистрации;
- вход/выход, сброс пароля;
- редактирование профиля и удаление профиля;
- список пользователей для суперпользователя;
- удаление неактивных пользователей;
- сигнал, удаляющий старый файл аватара при замене (вместо
  `django-cleanup`).

### home

Только главная страница:

- `IndexView`;
- простая hero-секция;
- блок с описанием готовых возможностей;
- кнопки входа, регистрации, профиля и админ-панели;
- на десктопе секции делят высоту экрана, поэтому главная помещается
  без вертикальной прокрутки.

Контакты, тарифы, юридические страницы и доменные разделы не включены.

### templates

- `layout/base.html` — общий каркас;
- `layout/header/*` — шапка и меню пользователя;
- `layout/footer/footer.html` — простой подвал;
- `layout/components/*` — сообщения, модальные окна, спиннеры, favicons;
- `layout/404.html`, `layout/access_denied.html`;
- `registration/*` — вход, регистрация, выход, сброс пароля и письмо;
- `admin/base_site.html` — стили админ-панели.

### static

Минимальный, но рабочий набор:

- `css/main.css` — заранее скомпилированные стили;
- `css/admin.css` — стили админ-панели;
- `css/*.scss` — исходники для будущих правок;
- `bootstrap/scss` — исходники Bootstrap для перекомпиляции;
- `bootstrap/js/bootstrap.bundle.min.js`;
- `bootstrap/icons` — Bootstrap Icons (только `woff2`);
- `htmx/htmx.min.js`;
- `js/jquery-3.7.1.min.js`;
- `js/script.js` — прокрутка, мини-меню, сообщения, предпросмотр аватара,
  tooltips;
- `js/admin.js` — предпросмотр изображений в админке;
- `fonts/Roboto` — Regular, Medium, Bold, Black;
- `img/logo.png` — логотип проекта;
- `img/favicon.ico`, `img/favicon-16x16.png`, `img/favicon-32x32.png`,
  `img/favicon-64x64.png`, `img/apple-touch-icon.png` — иконки;
- `img/no_photo.svg` — заглушка аватара.

Стили подключены как готовый CSS:

```django
<link href="{% static 'css/main.css' %}" rel="stylesheet">
```

`django-sass-processor` и `libsass` в рантайме не используются.

### Переменные .env

`scaffold/src/.env.example` содержит:

| Переменная | Назначение |
|---|---|
| `SECRET_KEY` | секретный ключ Django; генерируется скриптом |
| `DEBUG` | режим отладки |
| `ALLOWED_HOSTS` | разрешённые хосты через запятую |
| `DATABASE_NAME` | имя SQLite-файла |
| `DB_ENGINE`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | PostgreSQL |
| `SITE_NAME` | название проекта в интерфейсе |
| `SITE_DESCRIPTION` | описание для meta-тегов |
| `EMAIL_BACKEND` | backend почты; в DEBUG — console |
| `DEFAULT_FROM_EMAIL` | адрес отправителя |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | SMTP |
| `EMAIL_USE_TLS`, `EMAIL_USE_SSL` | TLS/SSL |

В DEBUG письма подтверждения и сброса пароля печатаются в консоль.
Для production нужно указать SMTP-настройки и сменить `EMAIL_BACKEND`.

---

## Работа с пользователями

- Вход выполняется по e-mail.
- При регистрации создаётся неактивный пользователь.
- На e-mail отправляется ссылка активации.
- В DEBUG ссылка и письмо видны в консоли.
- После активации пользователь может войти.
- В профиле можно заменить аватар; новый снимок показывается сразу после
  выбора файла, ещё до сохранения.
- После сохранения профиля выводится сообщение «Данные успешно обновлены».
- Старый файл аватара удаляется сигналом.
- Суперпользователь создаётся скриптом с e-mail и паролем.
- Суперпользователь видит список пользователей и может удалять неактивных.
- Самостоятельное удаление суперпользователя запрещено.

---

## Статика и SCSS

Готовые CSS-файлы уже лежат в `scaffold/src/static/css/`.
Если нужно изменить SCSS-исходники, перекомпилируйте CSS вручную.

Вариант с Dart Sass:

```bash
sass src/static/css/main.scss src/static/css/main.css
sass src/static/css/admin.scss src/static/css/admin.css
```

Вариант с Python-пакетом `libsass` (устаревший, но совместимый с текущими
исходниками):

```bash
python -m pip install libsass
python - <<'PY'
import sass
base = 'src/static'
for name in ('main', 'admin'):
    css = sass.compile(
        filename=f'{base}/css/{name}.scss',
        include_paths=[base],
    )
    open(f'{base}/css/{name}.css', 'w', encoding='utf-8').write(css)
PY
```

После компиляции `main.css` и `admin.css` нужно закоммитить в проект.

---

## Зависимости генерируемого проекта

В `scaffold/requirements.txt` зафиксированы:

| Пакет | Версия | Назначение |
|---|---|---|
| Django | 6.1.4 (заменяется скриптом) | веб-фреймворк |
| django-bootstrap5 | 26.4 | Bootstrap 5 в шаблонах |
| django-htmx | 1.29.0 | HTMX-интеграция |
| django-widget-tweaks | 1.6.0 | настройка виджетов форм |
| django-simple-captcha | 0.8.0 | капча |
| Pillow | 13.0.0 | изображения и аватары |
| python-dotenv | 1.2.4 | загрузка `.env` |
| pytils | 0.4.4 | транслитерация |

Транзитивно устанавливаются `asgiref`, `sqlparse` и
`django-ranged-response`.

Версия Django в `requirements.txt` автоматически заменяется на выбранную
в меню.

---

## Что исключено из заготовки

- приложения `core`, `projects`, `copilot`, `subscribes`;
- папки `public_html`, `archive`, `staticfiles`;
- содержимое `media` (кроме `.gitkeep`);
- `.planning`, `env.zip`, файлы сессий;
- `django-cleanup` — заменён сигналом;
- `django-sass-processor` и `libsass` — заменены готовым CSS;
- `typus`, `markdown`, `telepot`, `pytz`, `dadata`;
- сторонние брендовые изображения и доменные шаблоны исходного проекта.

---

## Безопасность и важные замечания

- В режиме исходников не запускайте генератор без `--target` внутри
  самого `create_django_project`: `src/` появится рядом с исходниками.
- Скрипт предупреждает, если целевой каталог похож на исходный
  проект-шаблон (`public_html`, `archive`, `.planning`).
- `scaffold/` удаляется только в режиме исходников и только если он
  лежит в целевом каталоге, после успешной генерации и после
  подтверждения. В режиме `.pyz` временные ресурсы чистятся
  автоматически.
- `src/.env` создаётся с новым `SECRET_KEY`.
- `.env` и `env/` исключены из Git через `.gitignore`.
- Пароль суперпользователя не печатается в итоговом отчёте.
- Автозапускаемый `runserver` слушает только `127.0.0.1`. Для доступа
  из локальной сети запускайте сервер вручную с нужным адресом.
- Для production обязательно настройте `DEBUG=False`, `ALLOWED_HOSTS`,
  HTTPS-настройки и SMTP.

---

## Проверка

Полный цикл генерации проверен на:

- Python 3.11.2;
- Django 5.2.20 LTS;
- SQLite;
- `manage.py check`;
- миграции;
- создание суперпользователя;
- главная страница, вход, регистрация, сброс пароля, профиль, список
  пользователей;
- статические файлы;
- резервное создание `env/` через `virtualenv.pyz`, когда `python -m venv`
  падает из-за отсутствия `ensurepip`;
- сборка единого `.pyz` (~6.9 МиБ), его `--self-test`, `--help`,
  `--version` и запуск через shebang;
- полный цикл через единый `.pyz`: создание `env/` резервным способом,
  установка зависимостей, `startproject`, миграции, суперпользователь,
  `manage.py check`;
- ответы главной страницы, входа, регистрации, админ-входа и редиректа
  профиля через Django test client;
- автозапуск `runserver` после генерации и ответ `200` на
  `http://127.0.0.1:8000/` (браузер в тесте отключался через
  `--no-browser`, остановка — `Ctrl+C`);
- главная страница проверена в headless Chromium на 1024×768,
  1280×720, 1366×768, 1440×900 и 1920×1080 — без вертикальной прокрутки.

`.pyz` собран и проверен на Linux. Код запуска использует только
переносимые API Python (`pathlib`, `zipfile`, `subprocess`, `tempfile`,
`zipapp`), поэтому рассчитан также на Windows и macOS; отдельные
физические прогоны на этих ОС не выполнялись.

Django 6.1.4 и 6.0.11 LTS требуют Python 3.12+, поэтому на машине с
Python 3.11 они не запускались. По метаданным пакетов:
`django-bootstrap5`, `django-htmx` и `django-widget-tweaks` официально
поддерживают Django 6.1; `django-simple-captcha` требует Django >= 5.2
без верхней границы.

---

## Обновление генератора

Чтобы обновить версии зависимостей:

1. Измените версии в `scaffold/requirements.txt`.
2. При необходимости обновите `DJANGO_CHOICES` в `create_project.py`.
3. Проверьте совместимость пакетов с Django.
4. При изменении SCSS перекомпилируйте `main.css` и `admin.css`.
5. Прогоните генерацию на чистом каталоге и выполните:
   `manage.py check`, `migrate`, `createsuperuser`.
6. Пересоберите единый файл: `python3 build_single_file.py`.
7. Проверьте его: `python3 dist/cdp.pyz --self-test`.

---

## Возможные проблемы

**`ensurepip is not available` / нет `pip` в venv**

Генератор сначала пробует `python -m venv`, затем автоматически переходит
на `virtualenv.pyz`.

- В режиме `.pyz` ничего дополнительно делать не нужно: `virtualenv.pyz`
  уже встроен.
- В режиме исходников `virtualenv.pyz` должен лежать рядом
  с `create_project.py`. Можно создать окружение вручную (Linux/macOS):

```bash
./create-env.sh
```

После ручного создания окружения запустите генератор повторно — он
предложит использовать готовый `env/`.

Если и резервный способ не сработал, установите системный пакет
`python3-venv` (или `python3.12-venv`).

**`Permission denied` при запуске `./cdp.pyz`**

Выполните `chmod +x cdp.pyz` или запускайте через
интерпретатор: `python3 cdp.pyz`.

**`python: command not found` / `py` не найден**

На Linux/macOS обычно доступен `python3`, на Windows — `py` или `python`.
Проверьте версию: `python3 --version` (нужен 3.11+). `.pyz` не является
самостоятельным бинарником и требует установленного Python.

**`Не найдена папка scaffold`**

В режиме исходников `scaffold/` должен лежать рядом с `create_project.py`.
Либо используйте единый `.pyz`, где `scaffold` уже встроен.

**Проект создался не в том каталоге**

По умолчанию используется текущий каталог. Укажите нужный явно:
`--target /path/to/project`.

**Порт 8000 занят**

Укажите другой порт: `--port 8080`.

**Браузер не открылся**

Сервер всё равно запущен. Откройте адрес из подсказки вручную или
используйте `--no-browser`, чтобы не пытаться открывать браузер.

**Скрипт «завис» после создания проекта**

Это работает `runserver`. Остановите его через `Ctrl+C`. Для
неинтерактивного запуска используйте `--no-runserver`.

**`Каталог src уже существует`**

Удалите или переименуйте `src/` и запустите скрипт снова.

**`No matching distribution found for Django==6.1.4`**

Выбран Django 6.x, но используется Python 3.11 или ниже. Запустите скрипт
через Python 3.12+ либо выберите Django 5.2 LTS.

**Письмо не приходит**

В DEBUG используется console-backend: письмо печатается в терминал.
Для реальной отправки настройте SMTP в `src/.env`.

**Не отображаются стили**

Убедитесь, что `src/static/css/main.css` существует и что проект
запущен с `DEBUG=True` (или выполнен `collectstatic`).
