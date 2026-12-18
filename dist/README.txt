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

Linux / macOS:
  python3 cdp.pyz

  или:
  chmod +x cdp.pyz
  ./cdp.pyz
  ./cdp.pyz --target ~/projects/mysite


Параметры:
  --target DIR     куда создать проект (по умолчанию текущая папка)
  --port PORT      порт сервера (по умолчанию 8000)
  --no-runserver   не запускать сервер
  --no-browser     не открывать браузер
  --self-test      проверить файл и выйти
  --help           справка

После создания сервер работает в текущем терминале.
Остановить: Ctrl+C.