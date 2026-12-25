# Разработка

## Состав репозитория

```text
django_project_generator/
├── create_project.py      # интерактивный генератор (исходный режим)
├── build_single_file.py   # сборка единого .pyz
├── create-env.sh          # ручной запуск virtualenv.pyz (Linux/macOS)
├── virtualenv.pyz         # резервное создание env (zipapp virtualenv)
├── assets/
│   └── cdp_logo.ico       # исходник логотипа и favicon
├── scaffold/
│   ├── .gitignore         # копируется в корень нового проекта
│   ├── requirements.txt   # зависимости генерируемого проекта
│   ├── features/          # файлы опциональных компонентов
│   │   ├── auth_custom/src/    # приложение users
│   │   ├── auth_custom/tests/  # тесты users
│   │   ├── auth_standard/src/  # приложение accounts
│   │   ├── auth_standard/tests/# тесты accounts
│   │   ├── api/src/api/        # приложение DRF
│   │   ├── api/tests/          # тесты api
│   │   ├── chartjs/src/        # Chart.js, стили и секция лендинга
│   │   ├── tests/src/          # тесты home
│   │   └── ruff/ruff.toml      # конфиг линтера
│   ├── plain/             # заготовка «чистого Django»
│   │   ├── .gitignore
│   │   ├── requirements.txt
│   │   ├── README.md
│   │   └── src/           # настройки, маршруты, страница-заглушка
│   └── src/               # файлы, накладываемые на startproject
│       ├── .env.example
│       ├── project_package/
│       ├── common/
│       ├── home/
│       ├── templates/
│       ├── static/
│       ├── locale/
│       └── media/
├── dist/
│   ├── cdp.pyz            # создаётся build_single_file.py
│   ├── README.txt         # краткая памятка для поставки
│   ├── start.bat          # запуск в один клик (Windows)
│   └── start.sh           # запуск в один клик (Linux/macOS)
├── docs/
│   ├── USAGE.md
│   ├── TROUBLESHOOTING.md
│   ├── DEVELOPMENT.md
│   └── ASP.NET_SPEC.md    # ТЗ отдельного ASP.NET-генератора (не входит в .pyz)
└── README.md
```

`build_single_file.py` создаёт только `dist/cdp.pyz`. Файлы
`dist/README.txt`, `dist/start.bat` и `dist/start.sh` поддерживаются
вручную и не пересобираются.

## Устройство `.pyz`

- `build_single_file.py` копирует `create_project.py` как `__main__.py`,
  добавляет `scaffold/`, `virtualenv.pyz` и `README.md`.
- При запуске `scaffold` распаковывается во временный каталог, после чего
  работает обычная логика генерации.
- `virtualenv.pyz` запускается только если `python -m venv` не сработал.
- Временный каталог удаляется автоматически при выходе.
- Сборка и запуск используют только стандартную библиотеку Python и
  одинаково работают на Linux, macOS и Windows.
- Для Windows запускайте `py cdp.pyz`; shebang используется только
  на Unix-системах.

## Сборка

```bash
python3 build_single_file.py
```

Результат: `dist/cdp.pyz` (~6.9 МиБ). Внутри уже есть `scaffold`,
`virtualenv.pyz` и `README.md`; рядом ничего не нужно.

Сборщик в конце сам запускает `--self-test`. Проверить файл вручную:

```bash
python3 dist/cdp.pyz --self-test
python3 dist/cdp.pyz --help
python3 dist/cdp.pyz --version
```

`--self-test` проверяет целостность встроенных ресурсов и ничего не
создаёт в целевом каталоге.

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
- главная страница (лендинг) проверена в headless Chromium на
  1024×768, 1280×720, 1366×768, 1440×900 и 1920×1080 — hero, «О шаблоне»
  и «Стек технологий» занимают минимум высоту экрана, а на невысоких
  экранах блоки уплотняются, чтобы контент не вылезал за границы раздела;
- пресеты `plain` и `chartjs` проверены реальной генерацией: структура
  каталогов совпадает с ожидаемой, `manage.py check` без замечаний,
  страница `/` отдаёт `200`;
- раздел `#chartjs` проверен в headless Chromium на 1440×1100 и 760×1300:
  горизонтальная диаграмма, три карточки-показателя и легенда вписываются
  в лендинг, на узком экране карточки переносятся в одну колонку;
- `chartjs.css` — обычный CSS (без SCSS-вложенности), это проверяет
  отдельный блок `--self-test` («CSS фич: ок»).

`.pyz` собран и проверен на Linux. Код запуска использует только
переносимые API Python (`pathlib`, `zipfile`, `subprocess`, `tempfile`,
`zipapp`), поэтому рассчитан также на Windows и macOS; отдельные
физические прогоны на этих ОС не выполнялись.

Django 6.1.4 и 6.0.11 LTS требуют Python 3.12+, поэтому на машине с
Python 3.11 они не запускались. По метаданным пакетов:
`django-bootstrap5`, `django-htmx` и `django-widget-tweaks` официально
поддерживают Django 6.1; `django-simple-captcha` требует Django >= 5.2
без верхней границы.

## Обновление генератора

1. Измените версии в `scaffold/requirements.txt`.
2. При необходимости обновите `DJANGO_CHOICES` в `create_project.py`.
3. Проверьте совместимость пакетов с Django.
4. При изменении SCSS перекомпилируйте `main.css` и `admin.css`.
5. Прогоните генерацию на чистом каталоге и выполните:
   `manage.py check`, `migrate`, `createsuperuser`.
6. Пересоберите единый файл: `python3 build_single_file.py`.
7. Проверьте его: `python3 dist/cdp.pyz --self-test`.
8. При необходимости обновите `dist/README.txt` и `docs/`.

## Логотип и favicon

Исходник — `assets/cdp_logo.ico` (256×256, прозрачные углы). Из него
собирается весь набор в `scaffold/src/static/img/`:

```python
from PIL import Image

source = Image.open('assets/cdp_logo.ico').convert('RGBA')
BG = (26, 43, 99, 255)   # цвет круга в исходнике

def square(size, background=None):
    canvas = Image.new('RGBA', (size, size), background or (0, 0, 0, 0))
    canvas.alpha_composite(source.resize((size, size), Image.LANCZOS))
    return canvas

square(256).save('scaffold/src/static/img/logo.png', optimize=True)
for size in (16, 32, 64):
    square(size).save(f'scaffold/src/static/img/favicon-{size}x{size}.png')
square(180, BG).convert('RGB').save(
    'scaffold/src/static/img/apple-touch-icon.png'
)
square(256).save(
    'scaffold/src/static/img/favicon.ico',
    format='ICO',
    sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
)
```

Правила:

- `logo.png` — 256×256 с прозрачностью, круглый рисунок уже в исходнике,
  поэтому CSS-подложка не нужна: `border-radius: 50%` достаточно.
- `favicon.ico` должен быть **многоразмерным** — иначе Windows и старые
  браузеры берут единственный размер и мылят.
- `apple-touch-icon.png` — без альфы, на цвете `#1A2B63`: iOS закрашивает
  прозрачность чёрным.
- `theme-color` в `layout/components/favicons.html` совпадает с цветом
  логотипа.
- Шаблоны задают `width`/`height` у `<img>`, чтобы не было скачка вёрстки.

## Добавление опционального компонента

1. Положите файлы в `scaffold/features/<name>/src/` так, чтобы пути
   совпадали с путями внутри `src/` проекта.
2. Опишите фичу в словаре `FEATURES` в `create_project.py`:
   метку, описание, зависимости (`requires`) и строки `requirements`.
3. Добавьте имя в `FEATURE_ORDER` и при необходимости в `PRESETS`.
4. Если компонент требует правок в общих файлах, оберните их парными
   маркерами:

   ```python
   # feature:api
   ...
   # /feature:api
   ```

   ```html
   <!-- # feature:api -->
   ...
   <!-- # /feature:api -->
   ```

5. Добавьте фичу в проверки `--self-test` (наличие и отсутствие файлов
   для включённого и минимального набора).
6. Обновите `docs/USAGE.md`, `README.md` и `dist/README.txt`
   со списком флагов.

### Пресет `plain` (отдельная база)

`plain` — не фича, а вторая заготовка в `scaffold/plain/`, потому что
«чистый Django» не содержит ни `common/`, ни `home/`, ни статики, ни
авторизации. Копирование идёт через `scaffold_base(features)`: при
наличии `plain` в наборе берётся `scaffold/plain/`, иначе `scaffold/`.

- В `PRESETS` у каждого пресета есть `base: 'full' | 'plain'`;
  `resolve_features` для базы `plain` возвращает `('plain',)` и падает
  на любой включённый переключатель с лендингом.
- `is_plain(features)` используется в `copy_scaffold`,
  `write_requirements`, `makemigrations`, `create_superuser`
  и `main()` (вопрос о суперпользователе).
- В `plain` нет своих моделей: `makemigrations` пропускается, выполняется
  только `migrate`, а `createsuperuser` получает
  `DJANGO_SUPERUSER_USERNAME`.
- Ветку `plain` покрывает отдельный блок `--self-test`
  («Чистый Django: ок»).

### Chart.js

`chartjs` — обычная фича: `scaffold/features/chartjs/src/` содержит

- `static/chartjs/chart.umd.min.js` — локальная сборка Chart.js 4.4.7
  (без `sourceMappingURL`, чтобы не было запроса к CDN);
- `static/css/chartjs.css` — стили секции; это обычный CSS, а не SCSS:
  файл подключается напрямую и не собирается через `main.scss`;
- `static/js/chartjs-init.js` — данные и настройки диаграммы;
- `home/templates/home/components/chartjs.html` — секция `#chartjs`.

Подключение в `src/templates/layout/base.html`, вставка секции в
`home/index.html`, пункт меню в `layout/header/nav_links.html` и ссылка
в подвале обёрнуты маркерами `# feature:chartjs`. Версия библиотеки
указана в `static/chartjs/chart.umd.min.js` (заголовок файла) — при
обновлении замените файл целиком и проверьте `chartjs-init.js`.

## Режимы авторизации

Авторизация вынесена в отдельную ось и не входит в пресеты: в
`create_project.py` есть `AUTH_MODES` (`custom` → фича `auth_custom`,
`standard` → фича `auth_standard`), `AUTH_ORDER`, `DEFAULT_AUTH = 'custom'`
и `AUTH_MODE_BY_FEATURE`.

- `resolve_features(preset, overrides, auth)` добавляет auth-фичу последней.
- `--auth` задаёт режим из CLI; без флага мастер спрашивает его после
  выбора пресета.
- Порядок в `main()` важен: сначала `choose_features(...)` (пресет и
  `--auth`), затем данные суперпользователя. Иначе можно ввести e-mail,
  а получить проект с входом по `username` — и не войти.
- В `custom` логин — это e-mail, в `standard` и `plain` — `username`,
  который спрашивает `ask_username()` и передаётся в `createsuperuser`
  через `DJANGO_SUPERUSER_USERNAME`. E-mail в `standard` нужен только
  для писем.
- Итоговый отчёт и `--self-test` (через `inspect.getsource`) проверяют,
  что `choose_features` вызывается раньше шага «Суперпользователь».
- Файлы режимов лежат в `scaffold/features/auth_custom/src/` и
  `scaffold/features/auth_standard/src/`.
- Правки в общих файлах (`settings.py`, `urls.py`, шапка, подвал, лендинг,
  `README.md`, `api/serializers.py`) обёрнуты маркерами `feature:auth_custom`
  и `feature:auth_standard`.
- В обоих режимах совпадают имена URL (`profile_login`, `profile_signup`,
  `profile`, `*_modal`, `password_reset*`), поэтому шаблоны не дублируются.
- Тесты режимов лежат в `features/<name>/tests/src/` и копируются только
  при включённой фиче `tests`.

При добавлении нового режима достаточно завести фичу, добавить её в
`AUTH_MODES`/`AUTH_ORDER`, расставить маркеры и расширить `--self-test`.

## Отдельный генератор для ASP.NET

`docs/ASP.NET_SPEC.md` — ТЗ на отдельный проект `aspnet_project_generator`
(нативный .NET global tool `apg`). Документ описывает архитектуру, пресеты,
режимы авторизации, пайплайн, тесты и roadmap.

На текущий генератор он не влияет: `build_single_file.py` пакует только
`create_project.py`, `scaffold/`, `virtualenv.pyz` и `README.md`, поэтому
`docs/` можно менять без пересборки `cdp.pyz`. ТЗ ведётся вместе с
реализацией в отдельном репозитории; при расхождении приоритет у кода
нового репозитория.
