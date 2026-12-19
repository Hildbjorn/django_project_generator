# Использование

## Что делает генератор

1. Разбирает флаги `--target`, `--port`, `--self-test`, `--no-runserver`,
   `--no-browser`, `--plain`, `--verbose`, `--version`, `--preset`,
   `--auth` и переключатели фич `--api/--no-api`, `--chartjs/--no-chartjs`,
   `--tests/--no-tests`, `--ruff/--no-ruff`.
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
7. Запрашивает версию Django из списка, доступного для текущего Python.
8. Запрашивает состав проекта и режим авторизации: пресет или ручной
   выбор компонентов, затем `custom`/`standard`
   (см. «Состав проекта и пресеты»). Если передан `--preset`, `--auth`
   или любой переключатель фичи, вопрос не задаётся.
9. Запрашивает данные суперпользователя — уже зная режим авторизации:
   - в `custom` — e-mail (он же логин);
   - в `standard` и `plain` — логин (`username`, по умолчанию `admin`)
     и e-mail.
   - Пароль вводится скрыто и повторяется дважды.
   - Минимальная длина — 8 символов.
10. Создаёт виртуальное окружение `env/`.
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
11. Записывает `requirements.txt` в корень проекта с выбранной версией
    Django и строками зависимостей выбранных фич.
12. Устанавливает зависимости командой:
    `env/bin/python -m pip install -r requirements.txt`.
13. Создаёт `src/` и выполняет в нём:
    `django-admin startproject <project_name> .`.
14. Копирует заготовку в `src/`.
    - Для пресетов с лендингом берётся `scaffold/src/`:
      `scaffold/src/project_package/` копируется как `src/<project_name>/`,
      остальные приложения, шаблоны и статика копируются как есть.
    - Для пресета `plain` берётся `scaffold/plain/` целиком:
      настройки, маршруты, страница-заглушка, `.env.example`, `.gitignore`
      и `README.md`.
15. Копирует файлы выбранных фич из `scaffold/features/<name>/src/`.
    - Для `ruff` кладёт `ruff.toml` в корень проекта.
    - Тесты фич из `scaffold/features/<name>/tests/src/` копируются только
      при включённой фиче `tests`.
    - Для `plain` шаг пропускается: дополнительных фич у пресета нет.
16. Подставляет `__PROJECT_NAME__` и `__SITE_NAME__` во все текстовые файлы
    и удаляет блоки `# feature:<name>` отключённых фич.
17. Создаёт `src/.env` на основе `.env.example`.
    - Генерирует новый `SECRET_KEY`.
    - Подставляет название сайта.
18. Проверяет пароль валидаторами Django.
19. Выполняет:
    - `manage.py makemigrations users --noinput` (в режиме `--auth standard` —
      `makemigrations accounts`);
    - `manage.py migrate --noinput`
    - `manage.py createsuperuser --noinput`
    - `manage.py check`
    - в пресете `plain` шаг `makemigrations` пропускается: своих моделей
      в проекте нет, выполняется только `migrate`.
20. В режиме исходников спрашивает, удалить ли `scaffold/`, если он лежит
    в целевом каталоге. В режиме `.pyz` ничего не удаляет: временные
    ресурсы чистятся автоматически.
21. Печатает итоговую инструкцию запуска.
22. Если не указан `--no-runserver`, запускает
    `manage.py runserver 127.0.0.1:<port>` и после готовности сервера
    открывает браузер на `http://127.0.0.1:<port>/`.
    - `--port` меняет порт (по умолчанию 8000).
    - `--no-browser` запускает сервер без открытия браузера.
    - `Ctrl+C` останавливает сервер.

## Состав проекта и пресеты

Пресеты с лендингом используют общую базу: Django, приложение
пользователей, вход, регистрация, сброс пароля, капча, локальные
Bootstrap/HTMX/шрифты, SCSS и лендинг на главной. Пресет `plain`
собирается из отдельной заготовки `scaffold/plain/` и ничего из этого
не содержит.

| Пресет | Что создаётся |
|---|---|
| `plain` | только `django.contrib.*` (админка, auth, sessions), настройки, `.env`, `requirements.txt` с `Django` и `python-dotenv`, страница-заглушка `templates/home.html` |
| `minimal` | база с лендингом, без дополнительных компонентов |
| `standard` (по умолчанию) | база + DRF API: `djangorestframework`, `/api/health/`, `/api/me/` |
| `chartjs` | база + DRF API + локальный Chart.js и раздел «Скорость запуска» на главной |
| `full` | база + DRF API + Chart.js + smoke-тесты + `ruff.toml` |

Интерактивный мастер показывает список пресетов и пункт «Настроить
вручную», где каждый компонент включается отдельным вопросом
(`api`, `chartjs`, `tests`, `ruff`).

### Чистый Django

`--preset plain` — отдельная заготовка, а не набор переключателей:

- нет `common/`, `home/`, `users/`, `accounts/`, `api/`;
- нет Bootstrap, Bootstrap Icons, HTMX, шрифтов, SCSS и `django-simple-captcha`;
- нет кастомной авторизации: только `django.contrib.auth` и админка;
- `requirements.txt` содержит лишь `Django` и `python-dotenv`.

Поэтому `plain` несовместим с `--api`, `--chartjs`, `--tests`, `--ruff`:
любой включённый переключатель завершит запуск ошибкой с объяснением.
`--auth` для `plain` просто игнорируется с предупреждением, а
суперпользователь создаётся по `username`.

### Chart.js

Фича `chartjs` кладёт локальную сборку библиотеки
`src/static/chartjs/chart.umd.min.js` (в CDN не обращается), стили
`src/static/css/chartjs.css` и скрипт `src/static/js/chartjs-init.js`.
На главной появляется секция `#chartjs` с диаграммой «сколько времени
экономит генератор», а ссылка на неё — в выпадающем меню «Стек
технологий» и в подвале. Данные демонстрационные, их место —
`chartjs-init.js`.

### Режим авторизации

Режим авторизации — независимая от пресета ось, задаётся флагом
`--auth custom|standard` или отдельным вопросом мастера:

| Режим | Приложение | Модель | Вход |
|---|---|---|---|
| `custom` (по умолчанию) | `users` | `users.Profile`, `AUTH_USER_MODEL` | по e-mail |
| `standard` | `accounts` | `django.contrib.auth.User` | по `username` |

Набор URL в обоих режимах одинаковый — `/account/login/`,
`/account/signup/`, `/account/profile/`, `/account/logout/` и страницы
сброса пароля, поэтому общие шаблоны и ссылки в шапке работают без правок.
В `custom` дополнительно доступны аватар, компания, должность, телефон,
подтверждение e-mail и список пользователей для суперпользователя;
в `standard` профиль редактирует `username`, e-mail, имя и фамилию.

Режим выбирается **до** вопроса о суперпользователе, поэтому мастер
спрашивает ровно то, чем потом можно войти:

- `custom` — только e-mail (он же логин);
- `standard` — логин (`username`, по умолчанию `admin`) и e-mail,
  который используется для писем;
- `plain` — логин (`username`) и e-mail, как в `standard`.

Флаги для скриптов и CI:

```bash
python cdp.pyz --preset plain
python cdp.pyz --preset full
python cdp.pyz --preset chartjs
python cdp.pyz --preset minimal --api --chartjs
python cdp.pyz --no-ruff
python cdp.pyz --preset standard --no-api
python cdp.pyz --auth standard
```

- `--preset` задаёт базовый набор, а `--api/--no-api`,
  `--chartjs/--no-chartjs`, `--tests/--no-tests`, `--ruff/--no-ruff`
  переопределяют отдельные пункты.
- `--auth` выбирает режим авторизации и не влияет на пресет.
- Если задан `--preset`, `--auth` или хотя бы один переключатель, вопрос
  о составе не задаётся. Этого достаточно для неинтерактивных сценариев,
  отдельный флаг `--yes` не нужен.
- Выбранный состав и режим авторизации печатаются в сводке параметров.

Как это устроено в `scaffold`:

- `scaffold/features/<name>/src/` — файлы, которые появляются только
  с включённой фичей (приложения `users` и `accounts`, `api`, Chart.js);
- `scaffold/features/<name>/tests/src/` — тесты фичи, они копируются
  только при включённой фиче `tests`;
- `scaffold/features/ruff/ruff.toml` копируется в корень проекта;
- `scaffold/plain/` — отдельная заготовка «чистого Django» со своими
  настройками, `README.md` и `requirements.txt`;
- в обычных файлах scaffold используются парные маркеры
  `# feature:api` … `# /feature:api` (в шаблонах — внутри комментария
  `<!-- ... -->`); блоки выключенных фич удаляются при генерации;
- зависимости фич перечислены в словаре `FEATURES` в `create_project.py`
  и дописываются в `requirements.txt`;
- секция «Стек технологий» на лендинге показывает только то, что реально
  попало в проект.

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

## Интерфейс в терминале

Генератор оформлен как пошаговый мастер:

- приветственная рамка с версией, целевым каталогом и режимом запуска;
- цветные подсказки и проверка ввода имени проекта, e-mail и пароля;
- выбор версии Django в виде пронумерованного списка с описаниями;
- сводка параметров перед созданием;
- девять шагов с индикатором `[N/9]`, галочками и временем выполнения;
- спиннер и таймер для длительных операций (venv, pip, миграции);
- аккуратный итоговый отчёт с командами для ручного запуска.

Если терминал не поддерживает цвета или вывод перенаправлен в файл,
интерфейс автоматически переключается в простой текстовый режим.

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
    ├── users/                # режим --auth custom (по умолчанию)
    ├── accounts/             # режим --auth standard
    ├── home/
    ├── api/                  # пресеты standard, chartjs, full
    ├── templates/
    ├── static/               # в т.ч. chartjs/ при фиче Chart.js
    ├── media/
    ├── locale/
    └── db.sqlite3            # после migrate
```

В пресете `plain` структура другая — без приложений и статики:

```text
<целевой каталог>/
├── requirements.txt          # Django и python-dotenv
├── README.md
├── .gitignore
├── env/
└── src/
    ├── manage.py
    ├── .env
    ├── .env.example
    ├── <project_name>/
    │   ├── settings.py
    │   ├── urls.py
    │   ├── views.py
    │   ├── asgi.py
    │   └── wsgi.py
    ├── templates/
    │   └── home.html
    └── db.sqlite3
```

В режиме исходников рядом также находятся `create_project.py`, `scaffold/`
и `virtualenv.pyz`; в режиме `.pyz` — сам `cdp.pyz`.
После генерации их можно удалить.

`src/` — это каталог проекта, пакет настроек называется так, как
пользователь назвал проект.

## Что входит в scaffold

### project_package

- `settings.py` — универсальные настройки:
  - загрузка `.env` из `src/.env`;
  - SQLite по умолчанию и возможность переключения на PostgreSQL;
  - модель пользователя: `users.Profile` в режиме `custom`
    (`AUTH_USER_MODEL`), стандартная `auth.User` в режиме `standard`;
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
- `templatetags/common_tags.py` — шаблонные фильтры и теги;
- `utils/dates.py` — работа с датами через `zoneinfo`;
- `utils/files.py` — пути загрузки и обработка изображений через Pillow;
- `utils/text.py` — текст, телефоны, slug, склонения;
- `utils/communications.py` — отправка email.

Доменные утилиты (`ai_*`, `financial`, `methodology_context`,
`progress_tags`) не включены.

`admin_utils.py` (изображения и даты в админ-панели) лежит в фиче
`auth_custom`: он нужен только `users/admin.py`.

### users (режим `--auth custom`)

Приложение пользователей на кастомной модели:

- модель `Profile` с авторизацией по e-mail и `AUTH_USER_MODEL`;
- поля профиля, аватар, компания, должность, телефон;
- регистрация с подтверждением e-mail;
- капча при регистрации;
- вход/выход, сброс пароля;
- редактирование профиля и удаление профиля;
- список пользователей для суперпользователя;
- удаление неактивных пользователей;
- сигнал, удаляющий старый файл аватара при замене (вместо
  `django-cleanup`).

### accounts (режим `--auth standard`)

Приложение аккаунтов на стандартной модели `django.contrib.auth.User`:

- регистрация с капчей;
- вход по `username`, выход, сброс пароля;
- страница профиля с редактированием `username`, e-mail, имени и фамилии;
- те же имена URL, что и в `users`, поэтому шаблоны и ссылки общие.

### home

Лендинг на главной странице:

- `IndexView`;
- hero-секция без логотипа: бейдж, заголовок, описание, чипы стека,
  кнопки входа, регистрации, профиля и админ-панели, пример запуска
  в «терминале» и краткая статистика;
- секция «О шаблоне Django проекта» с шагами запуска и карточками
  готовых возможностей;
- секция «Стек технологий» из трёх карточек: Backend, Frontend,
  Инфраструктура;
- секция «Скорость запуска» с диаграммой Chart.js — только при фиче
  `chartjs` (файл `home/components/chartjs.html` лежит в
  `scaffold/features/chartjs/src/home/templates/home/components/`);
- hero, «О шаблоне» и «Стек технологий» занимают минимум высоту экрана
  (hero — минус высота шапки); если контент выше, раздел растёт,
  подвал идёт следом;
- якоря `#hero`, `#about`, `#stack`, `#stack-backend`, `#stack-frontend`,
  `#stack-infra`, `#chartjs` — на них ведут ссылки в шапке (у «Стек
  технологий» выпадающее меню) и в подвале.

Контакты, тарифы, юридические страницы и доменные разделы не включены.

### templates

- `layout/base.html` — общий каркас;
- `layout/header/*` — шапка, меню разделов с dropdown и меню пользователя;
- `layout/footer/footer.html` — подвал со ссылками на разделы и стек;
- `layout/components/*` — сообщения, модальные окна, спиннеры, favicons;
- `layout/404.html`, `layout/access_denied.html`;
- `registration/*` — вход, регистрация, выход, сброс пароля и письмо;
- `admin/base_site.html` — шаблон админ-панели: иконки, стили и логотип.

### static

Минимальный, но рабочий набор:

- `css/main.css` — заранее скомпилированные стили;
- `css/admin.css` — стили админ-панели: переопределяют CSS-переменные
  Django под палитру проекта и повторяют типографику сайта; полный
  Bootstrap тут не подключается, потому что шаблоны админки не используют
  его классы, а его сброс перебивал стили Django;
- `css/*.scss` — исходники для будущих правок;
- `bootstrap/scss` — исходники Bootstrap для перекомпиляции;
- `bootstrap/js/bootstrap.bundle.min.js`;
- `bootstrap/icons` — Bootstrap Icons (только `woff2`);
- `htmx/htmx.min.js`;
- `js/script.js` — прокрутка, мини-меню, сообщения, предпросмотр аватара,
  tooltips;
- `js/admin.js` — предпросмотр изображений в админке;
- `chartjs/chart.umd.min.js`, `css/chartjs.css`, `js/chartjs-init.js` —
  только при фиче `chartjs`; библиотека лежит локально, к CDN обращений нет;
- `fonts/Roboto` — Regular, Medium, Bold, Black;
- `img/logo.png` — логотип проекта (256×256, из `cdp_logo.ico`),
  используется в шапке, мини-шапке, подвале и админ-панели;
- `img/favicon.ico` — многоразмерный (16/32/48/64/128/256);
- `img/favicon-16x16.png`, `img/favicon-32x32.png`,
  `img/favicon-64x64.png` — PNG-иконки;
- `img/apple-touch-icon.png` — 180×180 на фоне цвета логотипа
  (`#1A2B63`), без прозрачности: iOS закрашивает альфу чёрным.

`img/no_photo.svg` — заглушка аватара — лежит в фиче `auth_custom`
вместе с `common/admin_utils.py` и появляется только в кастомном режиме
авторизации.

Стили подключены как готовый CSS:

```django
<link href="{% static 'css/main.css' %}" rel="stylesheet">
```

`django-sass-processor` и `libsass` в рантайме не используются.

## Переменные .env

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
| `EMAIL_BACKEND` | backend почты; в `.env.example` — console |
| `DEFAULT_FROM_EMAIL` | адрес отправителя |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | SMTP |
| `EMAIL_USE_TLS`, `EMAIL_USE_SSL` | TLS/SSL |

В сгенерированном `.env` письма подтверждения и сброса пароля по умолчанию
печатаются в консоль (`EMAIL_BACKEND` задан в `.env.example`). Для
production укажите SMTP-настройки и смените `EMAIL_BACKEND`.

## Работа с пользователями

- Вход выполняется по e-mail.
- При регистрации создаётся неактивный пользователь.
- На e-mail отправляется ссылка активации.
- При настройках по умолчанию письмо и ссылка активации видны в консоли.
- После активации пользователь может войти.
- В профиле можно заменить аватар; новый снимок показывается сразу после
  выбора файла, ещё до сохранения.
- После сохранения профиля выводится сообщение «Данные успешно обновлены».
- Старый файл аватара удаляется сигналом.
- Суперпользователь создаётся скриптом с e-mail и паролем; в режимах
  `standard` и `plain` логин (`username`) запрашивается отдельно.
- Суперпользователь видит список пользователей и может удалять неактивных.
- Самостоятельное удаление суперпользователя запрещено.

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

## Зависимости генерируемого проекта

В `scaffold/requirements.txt` (пресеты с лендингом) зафиксированы:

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

`scaffold/plain/requirements.txt` содержит только `Django` и
`python-dotenv` — у «чистого Django» нет сторонних пакетов.

Chart.js в `requirements.txt` не попадает: это клиентская библиотека,
она лежит готовым файлом в `src/static/chartjs/chart.umd.min.js`.

Транзитивно устанавливаются `asgiref`, `sqlparse` и
`django-ranged-response`.

Версия Django в `requirements.txt` автоматически заменяется на выбранную
в меню.

## Что исключено из заготовки

- приложения `core`, `projects`, `copilot`, `subscribes`;
- папки `public_html`, `archive`, `staticfiles`;
- содержимое `media` (кроме `.gitkeep`);
- `.planning`, `env.zip`, файлы сессий;
- `django-cleanup` — заменён сигналом;
- `django-sass-processor` и `libsass` — заменены готовым CSS;
- `typus`, `markdown`, `telepot`, `pytz`, `dadata`;
- сторонние брендовые изображения и доменные шаблоны исходного проекта.

## Безопасность и важные замечания

- В режиме исходников не запускайте генератор без `--target` внутри
  самого `django_project_generator`: `src/` появится рядом с исходниками.
- Скрипт предупреждает, если целевой каталог похож на исходный
  проект-шаблон (`public_html`, `archive`, `.planning`).
- `scaffold/` удаляется только в режиме исходников, только если он лежит
  в целевом каталоге, после успешной генерации и после подтверждения.
  В режиме `.pyz` временные ресурсы чистятся автоматически.
- `src/.env` создаётся с новым `SECRET_KEY`.
- `.env` и `env/` исключены из Git через `.gitignore`.
- Пароль суперпользователя не печатается в итоговом отчёте.
- Автозапускаемый `runserver` слушает только `127.0.0.1`. Для доступа
  из локальной сети запускайте сервер вручную с нужным адресом.
- Для production обязательно настройте `DEBUG=False`, `ALLOWED_HOSTS`,
  HTTPS-настройки и SMTP.
