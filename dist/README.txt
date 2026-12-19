cdp.pyz — генератор Django-проекта
=================================

Для чего
--------
Создаёт готовый Django-проект: окружение env, зависимости, настройки,
миграции, суперпользователя. Затем запускает runserver и открывает браузер.
Всё необходимое уже внутри одного файла cdp.pyz.

Требования
----------
- Python 3.11 или новее.
- Для Django 6.x — Python 3.12 или новее.
- Windows, Linux или macOS.
- Доступ в интернет для установки зависимостей проекта.

Запуск
------
Windows (PowerShell или cmd):
  python cdp.pyz
  python cdp.pyz --target C:\projects\mysite

  | или запустить:
  | start.bat

Linux / macOS:
  python3 cdp.pyz

  или:
  chmod +x cdp.pyz
  ./cdp.pyz
  ./cdp.pyz --target ~/projects/mysite

  | или запустить:
  | start.sh


Параметры:
  --target DIR     куда создать проект (по умолчанию текущая папка)
  --port PORT      порт сервера (по умолчанию 8000)
  --no-runserver   не запускать сервер
  --no-browser     не открывать браузер
  --plain          без цветов и анимации (для логов и CI)
  --verbose        показывать команды и полный вывод
  --self-test      проверить файл и выйти
  --preset NAME    состав: plain, minimal, standard (по умолчанию),
                   chartjs, full
  --api / --no-api           включить или выключить DRF API
  --chartjs / --no-chartjs   включить или выключить локальный Chart.js
  --tests / --no-tests       включить или выключить smoke-тесты
  --ruff / --no-ruff         включить или выключить конфиг ruff
  --auth MODE      авторизация: custom (по умолчанию) или standard
  --help           справка

Состав проекта:
  plain     - только Django и админка: без Bootstrap, HTMX, SCSS, капчи
              и кастомной авторизации; страница-заглушка
  minimal   - база: Django, лендинг, Bootstrap, HTMX, SCSS, авторизация
  standard  - база + DRF API (/api/health/ и /api/me/)
  chartjs   - база + DRF API + локальный Chart.js и график на главной
  full      - база + DRF API + Chart.js + тесты + ruff.toml

Пресет plain несовместим с --api, --chartjs, --tests и --ruff:
любой из этих флагов завершит запуск ошибкой. --auth для plain
игнорируется.

Авторизация (отдельно от пресета):
  custom    - приложение users: вход по e-mail, подтверждение почты,
              аватар, компания, телефон, список пользователей
  standard  - приложение accounts на стандартном django.contrib.auth.User:
              вход по username, регистрация, капча, профиль, сброс пароля

Логин суперпользователя спрашивается после выбора режима:
  custom    - e-mail (он же логин)
  standard  - username (по умолчанию admin) и e-mail для писем
  plain     - username (по умолчанию admin) и e-mail для писем

Если указан --preset, --auth или любой переключатель, вопрос о составе
не задаётся - удобно для скриптов и CI.

Генератор оформлен как пошаговый мастер: цветные подсказки,
индикатор шагов, таймер и аккуратный итоговый отчёт.
После создания сервер работает в текущем терминале.
Остановить: Ctrl+C.
