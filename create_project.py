#!/usr/bin/env python
"""
Генератор универсального Django-проекта на базе scaffold/.

Скрипт создаёт виртуальное окружение (через `python -m venv` или
резервный `virtualenv.pyz`, если стандартный способ недоступен),
устанавливает зависимости, выполняет `django-admin startproject`,
накладывает кастомные файлы, создаёт .env, применяет миграции и
создаёт суперпользователя.

Может запускаться как обычный скрипт из исходников или как единый
`.pyz`-архив, собранный `build_single_file.py`.
"""

import argparse
import atexit
import getpass
import keyword
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import webbrowser
import zipfile
from pathlib import Path

__version__ = '1.0.4'

MIN_PYTHON = (3, 11)
PROJECT_NAME_PLACEHOLDER = '__PROJECT_NAME__'
SITE_NAME_PLACEHOLDER = '__SITE_NAME__'


def detect_script_path():
    if sys.argv and sys.argv[0]:
        candidate = Path(sys.argv[0])
        if candidate.is_file():
            return candidate.resolve()
    return Path(__file__).resolve()


SCRIPT_PATH = detect_script_path()
IS_ZIPAPP = zipfile.is_zipfile(SCRIPT_PATH)
ARCHIVE_PATH = SCRIPT_PATH if IS_ZIPAPP else None
SCRIPT_DIR = SCRIPT_PATH.parent if IS_ZIPAPP else Path(__file__).resolve().parent

BASE_DIR = Path.cwd()
SCAFFOLD_DIR = SCRIPT_DIR / 'scaffold'
SRC_DIR = BASE_DIR / 'src'
ENV_DIR = BASE_DIR / 'env'
VIRTUALENV_PYZ = SCRIPT_DIR / 'virtualenv.pyz'
_TEMP_DIR = None

RESERVED_NAMES = {
    'admin',
    'accounts',
    'captcha',
    'common',
    'django',
    'env',
    'home',
    'locale',
    'manage',
    'media',
    'project_package',
    'scaffold',
    'src',
    'static',
    'templates',
    'users',
}

DJANGO_CHOICES = [
    {
        'version': '6.1.4',
        'label': 'Django 6.1.4 — самая свежая ветка',
        'description': 'Новейшие возможности Django.',
        'min_python': (3, 12),
        'max_python': None,
    },
    {
        'version': '6.0.11',
        'label': 'Django 6.0.11 LTS — долгосрочная поддержка',
        'description': 'Компромисс между свежестью и стабильностью.',
        'min_python': (3, 12),
        'max_python': None,
    },
    {
        'version': '5.2.20',
        'label': 'Django 5.2.20 LTS — максимальная совместимость',
        'description': 'Предыдущая LTS-ветка.',
        'min_python': (3, 11),
        'max_python': (3, 13),
    },
]

TRANSLITERATION = {
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'e',
    'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
    'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
    'ф': 'f', 'х': 'h', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sch',
    'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya',
}


def fail(message, code=1):
    print(f'\nОШИБКА: {message}', file=sys.stderr)
    raise SystemExit(code)


def configure_stdio():
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, 'reconfigure', None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding='utf-8', errors='replace')
        except (OSError, ValueError):
            pass


def port_number(value):
    try:
        port = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError('порт должен быть целым числом')
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError('порт должен быть в диапазоне 1..65535')
    return port


def parse_args():
    parser = argparse.ArgumentParser(
        description=(
            'Генератор универсального Django-проекта. '
            'Создаёт src/ и env/ в целевом каталоге.'
        ),
    )
    parser.add_argument(
        '--target',
        type=Path,
        default=None,
        metavar='DIR',
        help='целевой каталог (по умолчанию текущий каталог)',
    )
    parser.add_argument(
        '--self-test',
        action='store_true',
        help='проверить встроенные ресурсы и завершить работу',
    )
    parser.add_argument(
        '--port',
        type=port_number,
        default=8000,
        metavar='PORT',
        help='порт сервера разработки (по умолчанию 8000)',
    )
    parser.add_argument(
        '--no-runserver',
        action='store_true',
        help='не запускать runserver после создания проекта',
    )
    parser.add_argument(
        '--no-browser',
        action='store_true',
        help='не открывать браузер автоматически',
    )
    parser.add_argument(
        '--version',
        action='version',
        version=f'%(prog)s {__version__}',
    )
    return parser.parse_args()


def setup_target(target):
    global BASE_DIR, SRC_DIR, ENV_DIR

    path = Path(target).expanduser() if target else Path.cwd()
    path = path.resolve()
    if path.exists() and not path.is_dir():
        fail(f'Целевой путь не является каталогом: {path}')
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        fail(f'Не удалось создать целевой каталог {path}: {exc}')

    BASE_DIR = path
    SRC_DIR = BASE_DIR / 'src'
    ENV_DIR = BASE_DIR / 'env'


def safe_extract(archive, destination, members):
    destination = Path(destination).resolve()
    for member in members:
        target = (destination / member).resolve()
        if target != destination and destination not in target.parents:
            fail(f'Некорректный путь внутри архива: {member}')
    archive.extractall(destination, members=members)


def prepare_resources():
    global SCAFFOLD_DIR, VIRTUALENV_PYZ, _TEMP_DIR

    if not IS_ZIPAPP:
        SCAFFOLD_DIR = SCRIPT_DIR / 'scaffold'
        VIRTUALENV_PYZ = SCRIPT_DIR / 'virtualenv.pyz'
        return

    _TEMP_DIR = Path(tempfile.mkdtemp(prefix='create_django_project_'))
    atexit.register(shutil.rmtree, _TEMP_DIR, ignore_errors=True)

    with zipfile.ZipFile(ARCHIVE_PATH) as archive:
        names = archive.namelist()
        scaffold_members = [
            name for name in names
            if name == 'scaffold' or name.startswith('scaffold/')
        ]
        if not scaffold_members:
            fail('В архиве отсутствует папка scaffold.')
        safe_extract(archive, _TEMP_DIR, scaffold_members)
        if 'virtualenv.pyz' in names:
            safe_extract(archive, _TEMP_DIR, ['virtualenv.pyz'])

    SCAFFOLD_DIR = _TEMP_DIR / 'scaffold'
    VIRTUALENV_PYZ = _TEMP_DIR / 'virtualenv.pyz'


def run_self_test():
    print(f'Версия       : {__version__}')
    print(f'Режим        : {"zipapp" if IS_ZIPAPP else "исходники"}')
    if IS_ZIPAPP:
        print(f'Архив        : {ARCHIVE_PATH}')
    print(f'Scaffold     : {SCAFFOLD_DIR}')
    check_scaffold()

    required = (
        'src/project_package/settings.py',
        'src/users/models.py',
        'src/home/views.py',
        'src/templates/layout/base.html',
        'src/static/css/main.css',
        'src/static/img/logo.png',
        'src/static/img/favicon.ico',
        'src/static/img/apple-touch-icon.png',
        'src/.env.example',
    )
    for relative in required:
        if not (SCAFFOLD_DIR / relative).is_file():
            fail(f'В scaffold отсутствует обязательный файл: {relative}')

    files = [path for path in SCAFFOLD_DIR.rglob('*') if path.is_file()]
    print(f'Файлов       : {len(files)}')

    global BASE_DIR, SRC_DIR
    old_base, old_src = BASE_DIR, SRC_DIR
    try:
        with tempfile.TemporaryDirectory(
            prefix='create_django_project_copy_'
        ) as tmp:
            BASE_DIR = Path(tmp)
            SRC_DIR = BASE_DIR / 'src'
            SRC_DIR.mkdir()
            copy_scaffold('self_test', quiet=True)
            copied = (
                SRC_DIR / 'self_test' / 'settings.py',
                SRC_DIR / 'users' / 'models.py',
                SRC_DIR / 'templates' / 'layout' / 'base.html',
                SRC_DIR / 'static' / 'css' / 'main.css',
                BASE_DIR / '.gitignore',
            )
            for path in copied:
                if not path.exists():
                    fail(f'Самопроверка: не найден {path}')
    finally:
        BASE_DIR, SRC_DIR = old_base, old_src
    print('Копирование  : ок')

    if VIRTUALENV_PYZ.is_file():
        if not zipfile.is_zipfile(VIRTUALENV_PYZ):
            fail('virtualenv.pyz повреждён: это не zip-архив.')
        with zipfile.ZipFile(VIRTUALENV_PYZ) as archive:
            if '__main__.py' not in archive.namelist():
                fail('virtualenv.pyz повреждён: нет __main__.py.')
        print(f'virtualenv   : {VIRTUALENV_PYZ.stat().st_size} байт')
    else:
        print('virtualenv   : не найден (резервный способ недоступен)')

    print('Самопроверка пройдена.')


def print_banner():
    print('=' * 64)
    print('Генератор Django-проекта')
    print('=' * 64)
    print(f'Целевой каталог: {BASE_DIR}')
    print(f'Режим          : {"единый .pyz" if IS_ZIPAPP else "исходники"}')


def check_python():
    if sys.version_info[:2] < MIN_PYTHON:
        fail(
            'Для генерации нужен Python 3.11 или новее. '
            f'Текущая версия: {sys.version.split()[0]}.'
        )


def check_scaffold():
    if not SCAFFOLD_DIR.is_dir():
        fail(f'Не найдена папка scaffold: {SCAFFOLD_DIR}')
    if not (SCAFFOLD_DIR / 'src' / 'project_package').is_dir():
        fail('В scaffold отсутствует src/project_package.')
    if not (SCAFFOLD_DIR / 'requirements.txt').is_file():
        fail('В scaffold отсутствует requirements.txt.')
    if not VIRTUALENV_PYZ.is_file():
        print(
            'Внимание: virtualenv.pyz не найден. '
            'Резервный способ создания виртуального окружения будет недоступен.'
        )


def check_target():
    if SRC_DIR.exists():
        fail(
            'Каталог src уже существует. '
            'Удалите его или переименуйте перед повторным запуском.'
        )


def check_template_repo():
    markers = ('public_html', 'archive', '.planning')
    if any((BASE_DIR / marker).exists() for marker in markers):
        print(
            '\nВнимание: целевой каталог похож на исходный проект-шаблон. '
            'Убедитесь, что выбрали правильный каталог для нового проекта.'
        )
        if not ask_yes_no('Продолжить?', default=False):
            fail('Генерация отменена.')


def transliterate(value):
    result = []
    for char in value.lower():
        result.append(TRANSLITERATION.get(char, char))
    return ''.join(result)


def sanitize_project_name(value):
    value = transliterate(value)
    value = re.sub(r'[^a-z0-9]+', '_', value)
    value = re.sub(r'_+', '_', value).strip('_')
    if not value:
        value = 'django_project'
    if not value[0].isalpha():
        value = f'project_{value}'
    return value[:50]


def default_project_name():
    name = sanitize_project_name(BASE_DIR.name)
    return name if validate_project_name(name) else 'django_project'


def validate_project_name(name):
    if not name:
        return False
    if len(name) > 50:
        return False
    if not re.fullmatch(r'[a-z][a-z0-9_]*', name):
        return False
    if not name.isidentifier():
        return False
    if keyword.iskeyword(name):
        return False
    if name in RESERVED_NAMES:
        return False
    return True


def ask_project_name():
    default = default_project_name()
    while True:
        answer = input(
            f'Имя проекта (snake_case, латиница) [{default}]: '
        ).strip()
        name = answer or default
        if validate_project_name(name):
            return name
        print(
            'Некорректное имя. Используйте латиницу, цифры и подчёркивания; '
            'имя должно начинаться с буквы и не совпадать с именами '
            'стандартных приложений.'
        )


def ask_yes_no(prompt, default=True):
    suffix = '[Y/n]' if default else '[y/N]'
    answer = input(f'{prompt} {suffix}: ').strip().lower()
    if not answer:
        return default
    return answer in {'y', 'yes', 'д', 'да'}


def ask_email():
    while True:
        email = input('E-mail суперпользователя: ').strip()
        if re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email):
            return email
        print('Некорректный e-mail. Попробуйте ещё раз.')


def ask_password():
    while True:
        password = getpass.getpass('Пароль суперпользователя: ')
        if len(password) < 8:
            print('Пароль должен содержать минимум 8 символов.')
            continue
        confirm = getpass.getpass('Повторите пароль: ')
        if password != confirm:
            print('Пароли не совпадают.')
            continue
        return password


def available_django_choices(python_version):
    available = []
    for choice in DJANGO_CHOICES:
        if python_version < choice['min_python']:
            continue
        max_python = choice['max_python']
        if max_python and python_version > max_python:
            continue
        available.append(choice)
    return available


def choose_django_version():
    python_version = sys.version_info[:2]
    available = available_django_choices(python_version)

    if not available:
        fail(
            'Нет доступных версий Django для текущей версии Python '
            f'{sys.version.split()[0]}.'
        )

    if python_version > (3, 14):
        print(
            'Внимание: Python новее 3.14 официально не проверялся '
            'с выбранными версиями Django.'
        )

    if len(available) == 1:
        choice = available[0]
        print(
            f'Для Python {sys.version.split()[0]} доступен только '
            f'{choice["label"]}.'
        )
        if python_version < (3, 12):
            print('Django 6.x требует Python 3.12 или новее.')
        return choice

    print('\nВыберите версию Django:')
    for index, choice in enumerate(available, start=1):
        print(f'  {index}) {choice["label"]}')
        print(f'     {choice["description"]}')

    while True:
        answer = input(f'Вариант [1]: ').strip()
        if not answer:
            return available[0]
        if answer.isdigit() and 1 <= int(answer) <= len(available):
            return available[int(answer) - 1]
        print('Введите номер варианта из списка.')


def venv_python():
    if os.name == 'nt':
        return ENV_DIR / 'Scripts' / 'python.exe'
    return ENV_DIR / 'bin' / 'python'


def venv_django_admin():
    if os.name == 'nt':
        return ENV_DIR / 'Scripts' / 'django-admin.exe'
    return ENV_DIR / 'bin' / 'django-admin'


def venv_environment():
    env = os.environ.copy()
    env['VIRTUAL_ENV'] = str(ENV_DIR)
    bin_dir = ENV_DIR / ('Scripts' if os.name == 'nt' else 'bin')
    env['PATH'] = str(bin_dir) + os.pathsep + env.get('PATH', '')
    env.setdefault('PYTHONUTF8', '1')
    env.setdefault('PYTHONIOENCODING', 'utf-8')
    return env


def run_command(command, cwd=None, env=None, capture=False, check=True, quiet=False):
    if env is None:
        env = os.environ.copy()
    env.setdefault('PYTHONUTF8', '1')
    env.setdefault('PYTHONIOENCODING', 'utf-8')
    env.setdefault('PIP_DISABLE_PIP_VERSION_CHECK', '1')

    if not quiet:
        print(f'\n> {" ".join(str(part) for part in command)}')
    sys.stdout.flush()
    return subprocess.run(
        [str(part) for part in command],
        cwd=str(cwd) if cwd else None,
        env=env,
        check=check,
        capture_output=capture,
        text=True,
        encoding='utf-8',
        errors='replace',
    )


def pip_works(python_exe):
    try:
        subprocess.run(
            [str(python_exe), '-m', 'pip', '--version'],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            check=True,
        )
        return True
    except (OSError, subprocess.CalledProcessError):
        return False


def env_usable(python_exe):
    return python_exe.exists() and pip_works(python_exe)


def find_virtualenv_pyz():
    for candidate in (VIRTUALENV_PYZ, SCAFFOLD_DIR / 'virtualenv.pyz'):
        if candidate.is_file():
            return candidate
    return None


def remove_env_dir():
    if not ENV_DIR.exists():
        return
    try:
        shutil.rmtree(ENV_DIR)
    except OSError as exc:
        fail(f'Не удалось удалить папку {ENV_DIR}: {exc}')


def create_env_with_venv():
    print(f'\nСоздаю виртуальное окружение: {ENV_DIR} (python -m venv)')
    result = run_command(
        [sys.executable, '-m', 'venv', ENV_DIR],
        capture=True,
        check=False,
    )
    if result.returncode != 0:
        print('Не удалось создать окружение через python -m venv.')
        message = (result.stderr or result.stdout or '').strip()
        if message:
            print(message)
        return False
    if env_usable(venv_python()):
        return True
    print('python -m venv создал папку env, но pip в окружении недоступен.')
    return False


def create_env_with_virtualenv_pyz():
    pyz = find_virtualenv_pyz()
    if pyz is None:
        print('Файл virtualenv.pyz не найден — резервный способ недоступен.')
        return False

    if ENV_DIR.exists():
        remove_env_dir()

    print(f'\nСоздаю виртуальное окружение: {ENV_DIR} (virtualenv.pyz)')
    result = run_command(
        [sys.executable, str(pyz), str(ENV_DIR)],
        capture=True,
        check=False,
    )
    if result.returncode != 0:
        print('Не удалось создать окружение через virtualenv.pyz.')
        message = (result.stderr or result.stdout or '').strip()
        if message:
            print(message)
        return False
    if env_usable(venv_python()):
        return True
    print('virtualenv.pyz создал папку env, но pip в окружении недоступен.')
    return False


def create_env():
    if create_env_with_venv():
        return True
    print('\nПробую резервный способ через virtualenv.pyz...')
    if create_env_with_virtualenv_pyz():
        return True
    return False


def prepare_venv():
    python_exe = venv_python()

    if ENV_DIR.exists():
        if env_usable(python_exe):
            if not ask_yes_no(
                'Виртуальное окружение env уже существует. Использовать его?',
                default=True,
            ):
                fail('Генерация отменена пользователем.')
            print(f'Использую существующее окружение: {ENV_DIR}')
            return python_exe
        print(
            'Папка env существует, но не похожа на рабочее виртуальное '
            'окружение (нет python или pip).'
        )
        if not ask_yes_no(
            'Пересоздать виртуальное окружение env?',
            default=True,
        ):
            fail('Генерация отменена пользователем.')
        remove_env_dir()

    if not create_env():
        remove_env_dir()
        fail(
            'Не удалось создать виртуальное окружение ни через '
            'python -m venv, ни через virtualenv.pyz. '
            'На Debian/Ubuntu установите пакет python3-venv '
            '(например: sudo apt install python3.12-venv) '
            'или запустите create-env.sh вручную, затем повторите запуск.'
        )

    python_exe = venv_python()
    if not env_usable(python_exe):
        fail(
            'Виртуальное окружение создано, но pip в нём недоступен. '
            'Установите python3-venv или запустите create-env.sh '
            'и повторите запуск.'
        )
    return python_exe


def write_requirements(django_version):
    template = (SCAFFOLD_DIR / 'requirements.txt').read_text(encoding='utf-8')
    lines = template.splitlines()
    updated = []
    replaced = False
    for line in lines:
        if re.fullmatch(r'Django==\S+', line.strip()):
            updated.append(f'Django=={django_version}')
            replaced = True
        else:
            updated.append(line)
    if not replaced:
        updated.insert(0, f'Django=={django_version}')

    requirements_path = BASE_DIR / 'requirements.txt'
    requirements_path.write_text('\n'.join(updated) + '\n', encoding='utf-8')
    print(f'Записан requirements.txt с Django {django_version}.')
    return requirements_path


def install_requirements(python_exe, requirements_path):
    print('\nУстанавливаю зависимости. Это может занять несколько минут...')
    run_command(
        [python_exe, '-m', 'pip', 'install', '-r', requirements_path],
        cwd=BASE_DIR,
        env=venv_environment(),
    )


def create_startproject(project_name, python_exe):
    SRC_DIR.mkdir(parents=True, exist_ok=False)
    django_admin = venv_django_admin()
    if django_admin.exists():
        command = [django_admin, 'startproject', project_name, '.']
    else:
        command = [python_exe, '-m', 'django', 'startproject', project_name, '.']
    run_command(command, cwd=SRC_DIR, env=venv_environment())
    print(f'Создан Django-проект {project_name} в {SRC_DIR}.')


def copy_scaffold(project_name, quiet=False):
    scaffold_src = SCAFFOLD_DIR / 'src'

    shutil.copytree(
        scaffold_src / 'project_package',
        SRC_DIR / project_name,
        dirs_exist_ok=True,
    )

    for item in scaffold_src.iterdir():
        if item.name == 'project_package':
            continue
        target = SRC_DIR / item.name
        if item.is_dir():
            shutil.copytree(item, target, dirs_exist_ok=True)
        else:
            shutil.copy2(item, target)

    gitignore = SCAFFOLD_DIR / '.gitignore'
    if gitignore.is_file():
        shutil.copy2(gitignore, BASE_DIR / '.gitignore')

    if not quiet:
        print('Кастомные файлы scaffold скопированы в src.')


def replace_placeholders(project_name):
    site_name = project_name.replace('_', ' ').title()
    replacements = {
        PROJECT_NAME_PLACEHOLDER: project_name,
        SITE_NAME_PLACEHOLDER: site_name,
    }

    for path in SRC_DIR.rglob('*'):
        if not path.is_file():
            continue
        try:
            content = path.read_text(encoding='utf-8')
        except (UnicodeDecodeError, OSError):
            continue
        updated = content
        for old, new in replacements.items():
            updated = updated.replace(old, new)
        if updated != content:
            path.write_text(updated, encoding='utf-8')

    return site_name


def write_env(site_name):
    env_example = SRC_DIR / '.env.example'
    if not env_example.is_file():
        fail('Не найден src/.env.example.')

    content = env_example.read_text(encoding='utf-8')
    secret_key = secrets.token_urlsafe(50)
    content = re.sub(
        r'^SECRET_KEY=.*$',
        f'SECRET_KEY={secret_key}',
        content,
        flags=re.MULTILINE,
    )
    content = content.replace(SITE_NAME_PLACEHOLDER, site_name)

    env_path = SRC_DIR / '.env'
    env_path.write_text(content, encoding='utf-8')
    print(f'Создан {env_path}.')


def manage_command(
    python_exe,
    *args,
    capture=False,
    extra_env=None,
    check=True,
    quiet=False,
):
    env = venv_environment()
    if extra_env:
        env.update(extra_env)
    return run_command(
        [python_exe, 'manage.py', *args],
        cwd=SRC_DIR,
        env=env,
        capture=capture,
        check=check,
        quiet=quiet,
    )


def validate_password_with_django(python_exe, password):
    code = (
        'import os\n'
        'from django.contrib.auth.password_validation import validate_password\n'
        'from django.core.exceptions import ValidationError\n'
        'try:\n'
        "    validate_password(os.environ.get('SU_PASSWORD', ''))\n"
        'except ValidationError as exc:\n'
        "    print('PASSWORD_ERROR:' + '|'.join(exc.messages))\n"
        '    raise SystemExit(2)\n'
    )
    result = manage_command(
        python_exe,
        'shell',
        '-c',
        code,
        capture=True,
        extra_env={'SU_PASSWORD': password},
        check=False,
        quiet=True,
    )
    output = f'{result.stdout}\n{result.stderr}'
    for line in output.splitlines():
        if line.startswith('PASSWORD_ERROR:'):
            return False, line.split(':', 1)[1].replace('|', ' ')
    if result.returncode != 0:
        return False, output.strip() or 'неизвестная ошибка валидации'
    return True, ''


def ensure_valid_password(python_exe, password):
    while True:
        valid, message = validate_password_with_django(python_exe, password)
        if valid:
            return password
        print(f'Пароль не прошёл валидацию Django: {message}')
        password = ask_password()


def makemigrations(python_exe):
    manage_command(python_exe, 'makemigrations', 'users', '--noinput')
    manage_command(python_exe, 'migrate', '--noinput')


def create_superuser(python_exe, email, password):
    manage_command(
        python_exe,
        'createsuperuser',
        '--noinput',
        extra_env={
            'DJANGO_SUPERUSER_EMAIL': email,
            'DJANGO_SUPERUSER_PASSWORD': password,
        },
    )


def run_checks(python_exe):
    manage_command(python_exe, 'check')


def cleanup_scaffold():
    if IS_ZIPAPP:
        return
    if SCAFFOLD_DIR != BASE_DIR / 'scaffold':
        return
    if not SCAFFOLD_DIR.exists():
        return
    if ask_yes_no(
        'Удалить папку scaffold после успешной генерации?',
        default=True,
    ):
        shutil.rmtree(SCAFFOLD_DIR)
        print('Папка scaffold удалена.')
    else:
        print('Папка scaffold оставлена.')


def print_summary(project_name, django_version, email, port):
    activate = (
        r'env\Scripts\activate'
        if os.name == 'nt'
        else 'source env/bin/activate'
    )
    print('\n' + '=' * 64)
    print('Проект успешно создан!')
    print('=' * 64)
    print(f'Каталог проекта : {SRC_DIR}')
    print(f'Пакет настроек  : {project_name}')
    print(f'Django          : {django_version}')
    print(f'Python          : {sys.version.split()[0]}')
    print(f'Окружение       : {ENV_DIR}')
    print(f'Суперпользователь: {email}')
    print(f'.env            : {SRC_DIR / ".env"}')
    print(f'Сайт            : http://127.0.0.1:{port}/')
    print(f'Админ-панель    : http://127.0.0.1:{port}/admin/')
    print('\nРучной запуск:')
    print(f'  {activate}')
    print('  cd src')
    print(f'  python manage.py runserver 127.0.0.1:{port}')
    print('=' * 64)


def wait_for_server(process, host, port, timeout=15.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            return False
        try:
            with socket.create_connection((host, port), timeout=0.5):
                return True
        except OSError:
            time.sleep(0.2)
    return process.poll() is None


def terminate_process(process):
    if process.poll() is not None:
        return
    try:
        process.terminate()
    except OSError:
        return
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        try:
            process.kill()
        except OSError:
            pass
        process.wait()


def launch_dev_server(python_exe, port, open_browser=True):
    url = f'http://127.0.0.1:{port}/'
    command = [
        str(python_exe),
        'manage.py',
        'runserver',
        f'127.0.0.1:{port}',
    ]

    print('\nЗапускаю сервер разработки...')
    print(f'  {url}')
    print('  Остановить: Ctrl+C', flush=True)

    try:
        process = subprocess.Popen(
            command,
            cwd=str(SRC_DIR),
            env=venv_environment(),
        )
    except OSError as exc:
        print(f'Не удалось запустить runserver: {exc}', file=sys.stderr)
        return

    try:
        ready = wait_for_server(process, '127.0.0.1', port)
        if ready and process.poll() is None:
            if open_browser:
                try:
                    opened = webbrowser.open(url)
                except Exception:
                    opened = False
                if opened:
                    print(f'Браузер открыт: {url}')
                else:
                    print(f'Не удалось открыть браузер. Откройте вручную: {url}')
            else:
                print(f'Откройте в браузере: {url}')
        elif process.poll() is not None:
            print('Сервер завершился до открытия браузера. Смотрите сообщение выше.')
        else:
            print(f'Сервер не ответил за 15 секунд. Откройте вручную: {url}')

        process.wait()
    except KeyboardInterrupt:
        print('\nОстанавливаю сервер...')
        terminate_process(process)
        print('Сервер остановлен.')
    finally:
        if process.poll() is None:
            terminate_process(process)


def main():
    configure_stdio()
    args = parse_args()
    check_python()
    prepare_resources()

    if args.self_test:
        run_self_test()
        return

    setup_target(args.target)
    print_banner()
    check_scaffold()
    check_target()
    check_template_repo()

    project_name = ask_project_name()
    django_choice = choose_django_version()
    email = ask_email()
    password = ask_password()

    print('\nПараметры генерации:')
    print(f'  Имя проекта : {project_name}')
    print(f'  Django      : {django_choice["version"]}')
    print(f'  Python      : {sys.version.split()[0]}')
    print(f'  E-mail SU   : {email}')

    if not ask_yes_no('Создать проект?', default=True):
        print('Генерация отменена.')
        return

    python_exe = prepare_venv()
    requirements_path = write_requirements(django_choice['version'])
    install_requirements(python_exe, requirements_path)

    create_startproject(project_name, python_exe)
    copy_scaffold(project_name)
    site_name = replace_placeholders(project_name)
    write_env(site_name)

    password = ensure_valid_password(python_exe, password)
    makemigrations(python_exe)
    create_superuser(python_exe, email, password)
    run_checks(python_exe)

    cleanup_scaffold()
    print_summary(project_name, django_choice['version'], email, args.port)

    if args.no_runserver:
        print('\nСервер разработки не запущен (--no-runserver).')
        return

    launch_dev_server(
        python_exe,
        args.port,
        open_browser=not args.no_browser,
    )


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\nГенерация прервана пользователем.', file=sys.stderr)
        raise SystemExit(130)
    except EOFError:
        print('\nГенерация прервана: ввод недоступен.', file=sys.stderr)
        raise SystemExit(130)
    except subprocess.CalledProcessError as exc:
        print(
            f'\nОШИБКА: команда завершилась с кодом {exc.returncode}.',
            file=sys.stderr,
        )
        raise SystemExit(exc.returncode or 1)
