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
import inspect
import keyword
import os
import re
import secrets
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
import zipfile
from pathlib import Path

__version__ = '1.2.0'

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

FEATURES = {
    'api': {
        'label': 'DRF API',
        'description': 'djangorestframework, /api/health/ и /api/me/',
        'requires': (),
        'requirements': (
            'djangorestframework==3.18.3',
        ),
    },
    'chartjs': {
        'label': 'Chart.js',
        'description': 'локальная библиотека графиков и раздел с графиком',
        'requires': (),
        'requirements': (),
    },
    'tests': {
        'label': 'Тесты',
        'description': 'smoke-тесты главной и аккаунтов',
        'requires': (),
        'requirements': (),
    },
    'ruff': {
        'label': 'ruff',
        'description': 'линтер и форматтер с готовым ruff.toml',
        'requires': (),
        'requirements': (),
    },
}

FEATURE_ORDER = ('api', 'chartjs', 'tests', 'ruff')

AUTH_MODES = {
    'custom': {
        'label': 'Кастомный users',
        'description': (
            'вход по e-mail, профиль с аватаром, подтверждение почты, '
            'список пользователей'
        ),
        'feature': 'auth_custom',
    },
    'standard': {
        'label': 'Стандартный Django',
        'description': (
            'django.contrib.auth.User с username, простая регистрация '
            'и страница профиля'
        ),
        'feature': 'auth_standard',
    },
}

AUTH_ORDER = ('custom', 'standard')
DEFAULT_AUTH = 'custom'
AUTH_MODE_BY_FEATURE = {
    data['feature']: mode for mode, data in AUTH_MODES.items()
}

# База проекта: full — лендинг, Bootstrap, HTMX, SCSS и авторизация;
# plain — только Django и админка.
BASE_FULL = 'full'
BASE_PLAIN = 'plain'
PLAIN_FEATURE = 'plain'

PRESETS = {
    'plain': {
        'label': 'Чистый Django',
        'description': 'только Django и админка, без дополнений',
        'features': (),
        'base': BASE_PLAIN,
    },
    'minimal': {
        'label': 'Минимальный',
        'description': 'база с лендингом, без DRF и надстроек',
        'features': (),
        'base': BASE_FULL,
    },
    'standard': {
        'label': 'Стандартный',
        'description': 'база + DRF API',
        'features': ('api',),
        'base': BASE_FULL,
    },
    'chartjs': {
        'label': 'С графиками',
        'description': 'база + DRF API + локальный Chart.js',
        'features': ('api', 'chartjs'),
        'base': BASE_FULL,
    },
    'full': {
        'label': 'Полный',
        'description': 'база + DRF API + Chart.js + тесты + ruff',
        'features': ('api', 'chartjs', 'tests', 'ruff'),
        'base': BASE_FULL,
    },
}

DEFAULT_PRESET = 'standard'

MARKER_SUFFIXES = {'.py', '.html', '.txt', '.toml', '.md', '.example', '.cfg', '.ini'}
ROOT_TEXT_FILES = {'README.md', 'requirements.txt'}
FEATURE_MARKER_RE = re.compile(
    r'^(?:<!--\s*)?#\s*(/?)\s*feature:([a-z_]+)(?:\s*-->)?$'
)

TRANSLITERATION = {
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'e',
    'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
    'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
    'ф': 'f', 'х': 'h', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sch',
    'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya',
}


def enable_windows_ansi():
    if os.name != 'nt':
        return
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except Exception:
        pass


class Console:
    """Аккуратный вывод в терминал с безопасным fallback для логов."""

    WIDTH = 64
    COLORS = {
        'red': '31',
        'green': '32',
        'yellow': '33',
        'blue': '34',
        'magenta': '35',
        'cyan': '36',
        'white': '37',
        'gray': '90',
    }

    def __init__(self):
        self.plain = not sys.stdout.isatty()
        self.verbose = False
        self.animate = False
        self.unicode = sys.stdout.isatty()

    def configure(self, plain=False, verbose=False):
        no_color = 'NO_COLOR' in os.environ
        dumb_term = os.environ.get('TERM', '').lower() == 'dumb'
        self.plain = (
            bool(plain)
            or no_color
            or dumb_term
            or not sys.stdout.isatty()
        )
        self.verbose = verbose
        self.animate = sys.stdout.isatty() and not self.plain
        self.unicode = not self.plain
        if os.name == 'nt' and not self.plain:
            enable_windows_ansi()

    def color(self, text, color=None, bold=False, dim=False):
        if self.plain or (color is None and not bold and not dim):
            return text
        codes = []
        if bold:
            codes.append('1')
        if dim:
            codes.append('2')
        if color:
            codes.append(self.COLORS[color])
        return f'\033[{";".join(codes)}m{text}\033[0m'

    def bold(self, text):
        return self.color(text, bold=True)

    def dim(self, text):
        return self.color(text, dim=True)

    def cyan(self, text):
        return self.color(text, 'cyan')

    def mark(self, kind):
        unicode_marks = {
            'ok': '✔',
            'warn': '⚠',
            'error': '✖',
            'info': 'ℹ',
            'arrow': '→',
            'dot': '•',
            'prompt': '?',
        }
        ascii_marks = {
            'ok': '[ok]',
            'warn': '[!]',
            'error': '[x]',
            'info': '[i]',
            'arrow': '->',
            'dot': '*',
            'prompt': '?',
        }
        return (unicode_marks if self.unicode else ascii_marks)[kind]

    def rule(self, char=None):
        if char is None:
            char = '─' if self.unicode else '-'
        print(self.dim(char * self.WIDTH))

    def section(self, title):
        print()
        self.rule()
        print(self.color(title, 'cyan', bold=True))
        self.rule()

    def step(self, index, total, title):
        print()
        counter = f'[{index}/{total}]'
        filled = round(10 * index / total)
        if self.unicode:
            bar = '█' * filled + '░' * (10 - filled)
        else:
            bar = '#' * filled + '.' * (10 - filled)
        print(
            f'{self.color(counter, "cyan", bold=True)} '
            f'{self.color(bar, "cyan")} {self.bold(title)}'
        )

    def kv(self, key, value, width=20):
        print(f'  {self.dim(key.ljust(width))} {value}')

    def info(self, text):
        print(f'  {self.color(self.mark("info"), "blue")} {text}')

    def hint(self, text):
        print(f'  {self.dim(text)}')

    def ok(self, text):
        print(f'  {self.color(self.mark("ok"), "green")} {text}')

    def warn(self, text):
        print(f'  {self.color(self.mark("warn"), "yellow")} {text}')

    def error(self, text):
        mark = self.color(self.mark('error'), 'red', bold=True)
        print(f'  {mark} {self.color(text, "red")}', file=sys.stderr)

    def action(self, text):
        print(f'  {self.color(self.mark("arrow"), "cyan")} {text}', flush=True)

    def command(self, command):
        line = ' '.join(str(part) for part in command)
        print(f'  {self.dim("$ " + line)}', flush=True)

    def shell(self, command):
        print(f'  {self.cyan(command)}')

    def prompt(self, text, default=None):
        suffix = ''
        if default is not None:
            suffix = f' {self.dim(f"[{default}]")}'
        mark = self.color(self.mark('prompt'), 'cyan', bold=True)
        return input(f'{mark} {text}{suffix}: ')

    def ask(self, text, default=None):
        return self.prompt(text, default=default).strip()

    def banner(self):
        lines = [
            'Django Project Generator',
            f'v{__version__} · создание готового проекта',
        ]
        if self.unicode:
            top = '╭' + '─' * (self.WIDTH - 2) + '╮'
            bottom = '╰' + '─' * (self.WIDTH - 2) + '╯'
            side = '│'
        else:
            top = '+' + '-' * (self.WIDTH - 2) + '+'
            bottom = top
            side = '|'
        print(self.color(top, 'cyan'))
        for line in lines:
            padded = line.ljust(self.WIDTH - 4)
            print(
                self.color(side, 'cyan')
                + ' '
                + padded
                + ' '
                + self.color(side, 'cyan')
            )
        print(self.color(bottom, 'cyan'))
        self.kv('Целевой каталог', str(BASE_DIR))
        self.kv('Режим', 'единый .pyz' if IS_ZIPAPP else 'исходники')
        self.hint('Совет: Ctrl+C прерывает генерацию в любой момент.')

    def spinner(self, text):
        return Spinner(self, text)

    def dump_output(self, stdout='', stderr=''):
        chunks = []
        if stdout and stdout.strip():
            chunks.append(('stdout', stdout))
        if stderr and stderr.strip():
            chunks.append(('stderr', stderr))
        for label, text in chunks:
            lines = text.rstrip().splitlines()
            if len(lines) > 40:
                lines = ['...'] + lines[-40:]
            print(self.dim(f'  {label}:'))
            for line in lines:
                print(self.dim(f'    {line}'))


class Spinner:
    FRAMES = '⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏'
    ASCII_FRAMES = '|/-\\'

    def __init__(self, console, text):
        self.console = console
        self.text = text
        self.started = time.monotonic()
        self.stop_event = threading.Event()
        self.thread = None
        self.enabled = console.animate

    def start(self):
        if not self.enabled:
            self.console.action(self.text)
            return
        self.thread = threading.Thread(target=self.spin, daemon=True)
        self.thread.start()

    def spin(self):
        frames = self.FRAMES if self.console.unicode else self.ASCII_FRAMES
        index = 0
        while not self.stop_event.is_set():
            elapsed = time.monotonic() - self.started
            frame = frames[index % len(frames)]
            line = f'{frame} {self.text}  {elapsed:.0f} с'
            sys.stdout.write('\r\x1b[K' + self.console.dim(line))
            sys.stdout.flush()
            index += 1
            self.stop_event.wait(0.1)
        sys.stdout.write('\r\x1b[K')
        sys.stdout.flush()

    def stop(self):
        if not self.enabled:
            return
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=1.0)


class Steps:
    def __init__(self, total):
        self.total = total
        self.current = 0

    def next(self, title):
        self.current += 1
        UI.step(self.current, self.total, title)


UI = Console()


class ConfigError(Exception):
    """Некорректный состав проекта: обрабатывается как ошибка мастера."""


def fail(message, code=1):
    UI.error(message)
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
        '--plain',
        '--no-color',
        action='store_true',
        help='без цветов, рамок и анимации (для логов и CI)',
    )
    parser.add_argument(
        '--preset',
        choices=tuple(PRESETS),
        default=None,
        help=(
            'состав проекта: plain (чистый Django), minimal, '
            'standard (по умолчанию), chartjs или full; '
            'без флага мастер спросит вариант'
        ),
    )
    parser.add_argument(
        '--auth',
        choices=tuple(AUTH_MODES),
        default=None,
        help=(
            'авторизация: custom (кастомный users, по умолчанию) '
            'или standard (django.contrib.auth.User); '
            'для пресета plain не используется'
        ),
    )
    for name, data in FEATURES.items():
        parser.add_argument(
            f'--{name}',
            dest=f'feature_{name}',
            action='store_true',
            default=None,
            help=f'включить «{data["label"]}»: {data["description"]}',
        )
        parser.add_argument(
            f'--no-{name}',
            dest=f'feature_{name}',
            action='store_false',
            help=f'отключить «{data["label"]}»',
        )
    parser.add_argument(
        '-v',
        '--verbose',
        action='store_true',
        help='показывать команды и полный вывод подпроцессов',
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

    _TEMP_DIR = Path(tempfile.mkdtemp(prefix='django_project_generator_'))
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


def read_ico_sizes(path):
    """Читает список размеров из заголовка .ico (без внешних зависимостей)."""
    data = path.read_bytes()
    if len(data) < 6:
        fail('favicon.ico повреждён: файл короче заголовка.')
    reserved, kind, count = struct.unpack('<HHH', data[:6])
    if reserved != 0 or kind != 1 or count == 0:
        fail('favicon.ico повреждён: неверный заголовок ICO.')
    sizes = []
    for index in range(count):
        offset = 6 + index * 16
        if offset + 16 > len(data):
            fail('favicon.ico повреждён: обрезанная таблица записей.')
        width = data[offset] or 256
        height = data[offset + 1] or 256
        sizes.append((width, height))
    return sorted(sizes)


def run_self_test():
    UI.section(f'Самопроверка · v{__version__}')
    UI.kv('Версия', __version__)
    UI.kv('Режим', 'zipapp' if IS_ZIPAPP else 'исходники')
    if IS_ZIPAPP:
        UI.kv('Архив', str(ARCHIVE_PATH))
    UI.kv('Scaffold', str(SCAFFOLD_DIR))
    check_scaffold()

    required = (
        'src/project_package/settings.py',
        'src/home/views.py',
        'src/templates/layout/base.html',
        'src/static/css/main.css',
        'src/static/img/logo.png',
        'src/static/img/favicon.ico',
        'src/static/img/favicon-16x16.png',
        'src/static/img/favicon-32x32.png',
        'src/static/img/favicon-64x64.png',
        'src/static/img/apple-touch-icon.png',
        'src/.env.example',
        'features/auth_custom/src/users/models.py',
        'features/auth_custom/src/common/admin_utils.py',
        'features/auth_custom/src/static/img/no_photo.svg',
        'features/auth_standard/src/accounts/views.py',
        'features/api/src/api/urls.py',
        'features/chartjs/src/static/chartjs/chart.umd.min.js',
        'features/chartjs/src/home/templates/home/components/chartjs.html',
        'features/chartjs/src/static/js/chartjs-init.js',
        'features/chartjs/src/static/css/chartjs.css',
        'plain/src/project_package/settings.py',
        'plain/src/project_package/urls.py',
        'plain/src/project_package/views.py',
        'plain/src/templates/home.html',
        'plain/src/.env.example',
        'plain/README.md',
        'plain/requirements.txt',
        'plain/.gitignore',
    )
    for relative in required:
        if not (SCAFFOLD_DIR / relative).is_file():
            fail(f'В scaffold отсутствует обязательный файл: {relative}')

    # favicon.ico должен содержать несколько размеров, иначе браузеры
    # и проводник масштабируют единственную картинку.
    ico_path = SCAFFOLD_DIR / 'src/static/img/favicon.ico'
    sizes = read_ico_sizes(ico_path)
    if len(sizes) < 3:
        fail(f'favicon.ico содержит только размеры {sizes}.')
    UI.kv('favicon.ico', ', '.join(f'{w}×{h}' for w, h in sizes))

    files = [path for path in SCAFFOLD_DIR.rglob('*') if path.is_file()]
    UI.kv('Файлов', str(len(files)))

    global BASE_DIR, SRC_DIR
    old_base, old_src = BASE_DIR, SRC_DIR
    try:
        with tempfile.TemporaryDirectory(
            prefix='django_project_generator_copy_'
        ) as tmp:
            BASE_DIR = Path(tmp)
            SRC_DIR = BASE_DIR / 'src'
            SRC_DIR.mkdir()
            copy_scaffold(
                'self_test',
                quiet=True,
                features=(
                    'api',
                    'chartjs',
                    'tests',
                    'ruff',
                    AUTH_MODES['custom']['feature'],
                ),
            )
            replace_placeholders(
                'self_test',
                (
                    'api',
                    'chartjs',
                    'tests',
                    'ruff',
                    AUTH_MODES['custom']['feature'],
                ),
            )
            copied = (
                SRC_DIR / 'self_test' / 'settings.py',
                SRC_DIR / 'users' / 'models.py',
                SRC_DIR / 'common' / 'admin_utils.py',
                SRC_DIR / 'static' / 'img' / 'no_photo.svg',
                SRC_DIR / 'templates' / 'layout' / 'base.html',
                SRC_DIR / 'static' / 'css' / 'main.css',
                SRC_DIR / 'api' / 'urls.py',
                SRC_DIR / 'api' / 'tests.py',
                SRC_DIR / 'home' / 'tests.py',
                SRC_DIR / 'users' / 'tests.py',
                SRC_DIR / 'static' / 'chartjs' / 'chart.umd.min.js',
                SRC_DIR / 'static' / 'js' / 'chartjs-init.js',
                SRC_DIR / 'static' / 'css' / 'chartjs.css',
                SRC_DIR / 'home' / 'templates' / 'home' / 'components' / 'chartjs.html',
                BASE_DIR / '.gitignore',
            )
            for path in copied:
                if not path.exists():
                    fail(f'Самопроверка: не найден {path}')
            if (SRC_DIR / 'accounts').exists():
                fail('Самопроверка: в режиме custom появился accounts.')
            if (SRC_DIR / 'static' / 'js' / 'jquery-3.7.1.min.js').exists():
                fail('Самопроверка: в scaffold остался jQuery.')

            settings = SRC_DIR / 'self_test' / 'settings.py'
            text = settings.read_text(encoding='utf-8')
            if 'feature:' in text:
                fail('Самопроверка: в settings.py остались маркеры фич.')
            if 'rest_framework' not in text:
                fail('Самопроверка: в settings.py нет настроек DRF.')
            if "AUTH_USER_MODEL = 'users.Profile'" not in text:
                fail('Самопроверка: в settings.py нет AUTH_USER_MODEL.')
            layout = (
                SRC_DIR / 'templates' / 'layout' / 'base.html'
            ).read_text(encoding='utf-8')
            if 'feature:' in layout:
                fail('Самопроверка: в base.html остались маркеры фич.')
            if 'chart.umd.min.js' not in layout:
                fail('Самопроверка: Chart.js не подключён в base.html.')
            readme = (BASE_DIR / 'README.md').read_text(encoding='utf-8')
            for token in ('/api/', 'manage.py test', 'ruff'):
                if token not in readme:
                    fail(f'Самопроверка: в README.md нет «{token}».')
            if 'feature:' in readme:
                fail('Самопроверка: в README.md остались маркеры фич.')
    finally:
        BASE_DIR, SRC_DIR = old_base, old_src
    UI.ok('Копирование scaffold: ок')

    try:
        with tempfile.TemporaryDirectory(
            prefix='django_project_generator_copy_'
        ) as tmp:
            BASE_DIR = Path(tmp)
            SRC_DIR = BASE_DIR / 'src'
            SRC_DIR.mkdir()
            standard = AUTH_MODES['standard']['feature']
            copy_scaffold('minimal_test', quiet=True, features=(standard,))
            replace_placeholders('minimal_test', (standard,))
            if (SRC_DIR / 'api').exists():
                fail('Самопроверка: пресет minimal скопировал приложение api.')
            if (SRC_DIR / 'users').exists():
                fail('Самопроверка: режим standard оставил приложение users.')
            for relative in (
                'common/admin_utils.py',
                'static/img/no_photo.svg',
            ):
                if (SRC_DIR / relative).exists():
                    fail(f'Самопроверка: standard оставил {relative}.')
            if not (SRC_DIR / 'accounts' / 'urls.py').exists():
                fail('Самопроверка: режим standard не создал accounts.')
            text = (SRC_DIR / 'minimal_test' / 'settings.py').read_text(
                encoding='utf-8'
            )
            if 'feature:' in text:
                fail('Самопроверка: в settings.py остались маркеры фич.')
            if 'rest_framework' in text:
                fail('Самопроверка: пресет minimal оставил настройки DRF.')
            if 'AUTH_USER_MODEL' in text:
                fail('Самопроверка: режим standard задаёт AUTH_USER_MODEL.')
            if (SRC_DIR / 'home' / 'tests.py').exists():
                fail('Самопроверка: пресет minimal скопировал тесты.')
            readme = (BASE_DIR / 'README.md').read_text(encoding='utf-8')
            for token in ('/api/', 'ruff'):
                if token in readme:
                    fail(
                        'Самопроверка: README.md minimal упоминает '
                        f'«{token}».'
                    )
    finally:
        BASE_DIR, SRC_DIR = old_base, old_src
    UI.ok('Пресеты: ок')

    # «Чистый Django»: только Django, админка и страница-заглушка.
    try:
        with tempfile.TemporaryDirectory(
            prefix='django_project_generator_copy_'
        ) as tmp:
            BASE_DIR = Path(tmp)
            SRC_DIR = BASE_DIR / 'src'
            SRC_DIR.mkdir()
            plain_features = resolve_features('plain', {}, DEFAULT_AUTH)
            if plain_features != (PLAIN_FEATURE,):
                fail(
                    'Самопроверка: пресет plain собрал лишние фичи: '
                    f'{plain_features}.'
                )
            copy_scaffold('plain_test', quiet=True, features=plain_features)
            replace_placeholders('plain_test', plain_features)
            write_requirements('6.1.4', plain_features)
            for relative in (
                'common',
                'home',
                'users',
                'accounts',
                'api',
                'templates/layout',
                'static/css/main.css',
                'static/bootstrap',
                'static/htmx',
            ):
                if (SRC_DIR / relative).exists():
                    fail(f'Самопроверка: plain оставил {relative}.')
            for relative in (
                'plain_test/settings.py',
                'plain_test/urls.py',
                'plain_test/views.py',
                'templates/home.html',
                '.env.example',
            ):
                if not (SRC_DIR / relative).exists():
                    fail(f'Самопроверка: plain не создал {relative}.')
            text = (SRC_DIR / 'plain_test' / 'settings.py').read_text(
                encoding='utf-8'
            )
            for token in ('django_bootstrap5', 'captcha', 'users', 'accounts'):
                if token in text:
                    fail(f'Самопроверка: plain упоминает «{token}» в settings.')
            requirements = (BASE_DIR / 'requirements.txt')
            if not requirements.exists():
                fail('Самопроверка: plain не создал requirements.txt.')
            req_text = requirements.read_text(encoding='utf-8')
            for token in ('bootstrap', 'htmx', 'captcha', 'Pillow'):
                if token in req_text:
                    fail(f'Самопроверка: plain требует «{token}».')
            readme = (BASE_DIR / 'README.md').read_text(encoding='utf-8')
            for token in ('/api/', 'manage.py test', 'ruff'):
                if token in readme:
                    fail(f'Самопроверка: README.md plain упоминает «{token}».')
            if 'feature:' in readme:
                fail('Самопроверка: в README.md plain остались маркеры.')
            try:
                resolve_features('plain', {'api': True}, DEFAULT_AUTH)
            except ConfigError:
                pass
            else:
                fail('Самопроверка: plain разрешил включить DRF API.')
    finally:
        BASE_DIR, SRC_DIR = old_base, old_src
    UI.ok('Чистый Django: ок')

    # CSS файлов фич подключаются напрямую, без сборки SCSS,
    # поэтому в них не должно быть SCSS-синтаксиса.
    for css_path in sorted(
        (SCAFFOLD_DIR / 'features').glob('*/src/static/css/*.css')
    ):
        text = css_path.read_text(encoding='utf-8')
        rel = css_path.relative_to(SCAFFOLD_DIR)
        if '//' in text:
            fail(f'Самопроверка: в {rel} есть SCSS-комментарий //.')
        if re.search(r'^\s*&', text, re.MULTILINE):
            fail(f'Самопроверка: в {rel} осталась SCSS-вложенность.')
        if text.count('{') != text.count('}'):
            fail(f'Самопроверка: в {rel} несбалансированные скобки.')
    UI.ok('CSS фич: ок')

    # Порядок вопросов: режим авторизации и состав должны определиться
    # раньше, чем спрашиваются данные суперпользователя.
    try:
        main_source = inspect.getsource(main)
    except (OSError, TypeError):
        main_source = ''
    if not main_source:
        fail('Самопроверка: не удалось прочитать исходник main().')
    choose_at = main_source.find('features = choose_features(')
    superuser_at = main_source.find("UI.section('Суперпользователь')")
    email_at = main_source.find('ask_email()', max(superuser_at, 0))
    if superuser_at == -1:
        fail('Самопроверка: в main() нет шага «Суперпользователь».')
    if email_at == -1:
        fail('Самопроверка: шаг «Суперпользователь» не спрашивает e-mail.')
    if choose_at == -1 or choose_at > superuser_at:
        fail(
            'Самопроверка: состав и режим авторизации должны выбираться '
            'до данных суперпользователя.'
        )
    if 'ask_username()' not in main_source:
        fail('Самопроверка: нет вопроса о логине для режима standard.')
    if "DJANGO_SUPERUSER_USERNAME" not in inspect.getsource(create_superuser):
        fail('Самопроверка: username не передаётся в createsuperuser.')

    if VIRTUALENV_PYZ.is_file():
        if not zipfile.is_zipfile(VIRTUALENV_PYZ):
            fail('virtualenv.pyz повреждён: это не zip-архив.')
        with zipfile.ZipFile(VIRTUALENV_PYZ) as archive:
            if '__main__.py' not in archive.namelist():
                fail('virtualenv.pyz повреждён: нет __main__.py.')
        UI.ok(f'virtualenv: {VIRTUALENV_PYZ.stat().st_size} байт')
    else:
        UI.warn('virtualenv не найден (резервный способ недоступен)')

    UI.ok('Самопроверка пройдена.')


def print_banner():
    UI.banner()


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
    if not (SCAFFOLD_DIR / 'plain' / 'src' / 'project_package').is_dir():
        fail('В scaffold отсутствует plain/src/project_package.')
    if not (SCAFFOLD_DIR / 'plain' / 'requirements.txt').is_file():
        fail('В scaffold отсутствует plain/requirements.txt.')
    if not VIRTUALENV_PYZ.is_file():
        UI.warn(
            'virtualenv.pyz не найден. '
            'Резервный способ создания окружения будет недоступен.'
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
        UI.warn(
            'Целевой каталог похож на исходный проект-шаблон. '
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
    UI.hint('snake_case, латиница; например: my_project')
    while True:
        answer = UI.ask('Имя проекта', default=default)
        name = answer or default
        if validate_project_name(name):
            return name
        UI.error('Некорректное имя проекта.')
        suggested = sanitize_project_name(name)
        if suggested != name and validate_project_name(suggested):
            UI.hint(f'Можно использовать: {suggested}')
        UI.hint(
            'Нужны латиница, цифры и подчёркивания; имя начинается с буквы '
            'и не совпадает с именами стандартных приложений.'
        )


def ask_yes_no(prompt, default=True):
    suffix = 'Y/n' if default else 'y/N'
    answer = UI.ask(prompt, default=suffix).lower()
    if not answer:
        return default
    return answer in {'y', 'yes', 'д', 'да'}


def ask_email():
    UI.hint('Например: admin@example.com')
    while True:
        email = UI.ask('E-mail суперпользователя')
        if re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email):
            return email
        UI.error('Некорректный e-mail. Попробуйте ещё раз.')


def ask_username(default='admin'):
    """Логин суперпользователя для стандартной модели User."""
    UI.hint(
        'По этому логину вы войдёте на сайт и в админ-панель. '
        'Латиница, цифры и @ . + - _'
    )
    while True:
        username = UI.ask('Логин суперпользователя', default=default)
        username = (username or default).strip()
        if len(username) > 150:
            UI.error('Логин не должен быть длиннее 150 символов.')
            continue
        if not re.fullmatch(r'[\w.@+-]+', username):
            UI.error('Недопустимые символы в логине. Попробуйте ещё раз.')
            continue
        return username


def ask_password():
    mark = UI.color(UI.mark('prompt'), 'cyan', bold=True)
    UI.hint(
        'Минимум 8 символов. Django дополнительно проверит надёжность '
        'после установки зависимостей.'
    )
    while True:
        password = getpass.getpass(f'{mark} Пароль суперпользователя: ')
        if len(password) < 8:
            UI.error('Пароль должен содержать минимум 8 символов.')
            continue
        confirm = getpass.getpass(f'{mark} Повторите пароль: ')
        if password != confirm:
            UI.error('Пароли не совпадают.')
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
        UI.warn(
            'Python новее 3.14 официально не проверялся '
            'с выбранными версиями Django.'
        )

    if len(available) == 1:
        choice = available[0]
        UI.info(
            f'Для Python {sys.version.split()[0]} доступен только '
            f'{choice["label"]}.'
        )
        if python_version < (3, 12):
            UI.hint('Django 6.x требует Python 3.12 или новее.')
        return choice

    UI.section('Версия Django')
    UI.kv('Python', sys.version.split()[0])
    for index, choice in enumerate(available, start=1):
        print(
            f'  {UI.color(str(index), "cyan", bold=True)}) '
            f'{UI.bold(choice["label"])}'
        )
        print(f'     {UI.dim(choice["description"])}')
    UI.hint('По умолчанию — первый вариант.')

    while True:
        answer = UI.ask('Вариант', default='1')
        if not answer:
            return available[0]
        if answer.isdigit() and 1 <= int(answer) <= len(available):
            return available[int(answer) - 1]
        UI.error('Введите номер варианта из списка.')


def collect_feature_overrides(args):
    """Собирает явные --with/--no-* переключения из аргументов."""
    overrides = {}
    for name in FEATURE_ORDER:
        value = getattr(args, f'feature_{name}', None)
        if value is not None:
            overrides[name] = value
    return overrides


def all_feature_names():
    """Все имена фич, включая режимы базы и авторизации."""
    names = [PLAIN_FEATURE]
    names.extend(FEATURE_ORDER)
    for data in AUTH_MODES.values():
        names.append(data['feature'])
    return tuple(names)


def auth_feature(auth):
    if auth not in AUTH_MODES:
        raise ConfigError(f'Неизвестный режим авторизации: {auth}')
    return AUTH_MODES[auth]['feature']


def is_plain(features):
    """Проект собран на «чистом Django», без лендинга и авторизации."""
    return PLAIN_FEATURE in set(features)


def resolve_features(preset, overrides, auth=DEFAULT_AUTH):
    """Собирает набор фич из пресета, переключений и режима авторизации."""
    if preset not in PRESETS:
        raise ConfigError(f'Неизвестный пресет: {preset}')
    data = PRESETS[preset]
    if data['base'] == BASE_PLAIN:
        requested = [
            name for name, enabled in overrides.items()
            if enabled and name in FEATURES
        ]
        if requested:
            labels = ', '.join(
                f'«{FEATURES[name]["label"]}»' for name in requested
            )
            raise ConfigError(
                f'Пресет «{data["label"]}» не поддерживает опции: {labels}. '
                'Выберите базу с лендингом — например, minimal.'
            )
        return (PLAIN_FEATURE,)

    features = set(data['features'])
    for name, enabled in overrides.items():
        if name not in FEATURES:
            raise ConfigError(f'Неизвестная опция: {name}')
        if enabled:
            features.add(name)
        else:
            features.discard(name)
    for name in list(features):
        for required in FEATURES[name]['requires']:
            if required not in features:
                raise ConfigError(
                    f'Опция «{FEATURES[name]["label"]}» требует '
                    f'«{FEATURES[required]["label"]}».'
                )
    features.add(auth_feature(auth))
    order = all_feature_names()
    return tuple(name for name in order if name in features)


def feature_label(name):
    if name == PLAIN_FEATURE:
        return 'Чистый Django'
    if name in FEATURES:
        return FEATURES[name]['label']
    if name in AUTH_MODE_BY_FEATURE:
        return AUTH_MODES[AUTH_MODE_BY_FEATURE[name]]['label']
    return name


def describe_features(features):
    """Человекочитаемый состав проекта без служебных имён фич."""
    if is_plain(features):
        return 'только Django и админка'
    extras = [name for name in FEATURE_ORDER if name in features]
    auth = None
    for data in AUTH_MODES.values():
        if data['feature'] in features:
            auth = data['label']
            break
    parts = []
    if auth:
        parts.append(f'авторизация: {auth}')
    if extras:
        parts.append(', '.join(FEATURES[name]['label'] for name in extras))
    return '; '.join(parts) if parts else 'только база'


def feature_requirements(features):
    lines = []
    for name in FEATURE_ORDER:
        if name in features:
            lines.extend(FEATURES[name]['requirements'])
    return lines


def choose_auth_mode():
    """Спрашивает режим авторизации, если он не задан флагом --auth."""
    UI.section('Авторизация')
    keys = list(AUTH_ORDER)
    default_number = keys.index(DEFAULT_AUTH) + 1
    for index, key in enumerate(keys, start=1):
        data = AUTH_MODES[key]
        mark = ''
        if key == DEFAULT_AUTH:
            mark = UI.dim(' (по умолчанию)')
        print(
            f'  {UI.color(str(index), "cyan", bold=True)}) '
            f'{UI.bold(data["label"])}{mark}'
        )
        print(f'     {UI.dim(data["description"])}')
    while True:
        answer = UI.ask('Вариант', default=str(default_number))
        if not answer:
            return DEFAULT_AUTH
        if answer.isdigit() and 1 <= int(answer) <= len(keys):
            return keys[int(answer) - 1]
        UI.error('Введите номер варианта из списка.')


def choose_features(preset=None, overrides=None, auth=None):
    """Спрашивает состав проекта, если он не задан флагами."""
    overrides = overrides or {}
    if preset is not None or overrides or auth is not None:
        preset = preset or DEFAULT_PRESET
        if PRESETS[preset]['base'] == BASE_PLAIN and auth is not None:
            UI.warn(
                'Пресет «Чистый Django» не использует авторизацию — '
                'флаг --auth проигнорирован.'
            )
        return resolve_features(
            preset,
            overrides,
            auth or DEFAULT_AUTH,
        )

    UI.section('Состав проекта')
    UI.hint(
        'Пресеты с лендингом используют базу: Django, лендинг, Bootstrap, '
        'HTMX, SCSS. «Чистый Django» — только Django и админка.'
    )
    for index, (key, data) in enumerate(PRESETS.items(), start=1):
        mark = ''
        if key == DEFAULT_PRESET:
            mark = UI.dim(' (по умолчанию)')
        print(
            f'  {UI.color(str(index), "cyan", bold=True)}) '
            f'{UI.bold(data["label"])}{mark}'
        )
        print(f'     {UI.dim(data["description"])}')
    print(
        f'  {UI.color(str(len(PRESETS) + 1), "cyan", bold=True)}) '
        f'{UI.bold("Настроить вручную")}'
    )
    print(f'     {UI.dim("выбрать каждый пункт отдельно")}')

    preset_keys = list(PRESETS)
    default_number = preset_keys.index(DEFAULT_PRESET) + 1
    while True:
        answer = UI.ask('Вариант', default=str(default_number))
        if not answer:
            chosen = DEFAULT_PRESET
            break
        if answer.isdigit():
            number = int(answer)
            if 1 <= number <= len(preset_keys):
                chosen = preset_keys[number - 1]
                break
            if number == len(preset_keys) + 1:
                auth_mode = choose_auth_mode()
                return ask_features_manually(auth_mode)
        UI.error('Введите номер варианта из списка.')

    if PRESETS[chosen]['base'] == BASE_PLAIN:
        UI.hint(
            'В пресете «Чистый Django» других вопросов нет: '
            'только настройки и пустая страница.'
        )
        return resolve_features(chosen, {}, DEFAULT_AUTH)

    auth_mode = choose_auth_mode()
    return resolve_features(chosen, {}, auth_mode)


def ask_features_manually(auth=DEFAULT_AUTH):
    """Пошаговый выбор каждой опциональной фичи."""
    selected = set(PRESETS[DEFAULT_PRESET]['features'])
    UI.section('Дополнительные компоненты')
    UI.hint(
        'База (Django, лендинг, Bootstrap, HTMX, SCSS) '
        'входит всегда — ниже только опции.'
    )
    for name in FEATURE_ORDER:
        data = FEATURES[name]
        default = name in selected
        UI.info(f'{UI.bold(data["label"])} — {data["description"]}')
        if ask_yes_no('Включить?', default=default):
            selected.add(name)
        else:
            selected.discard(name)

    for name in list(selected):
        for required in FEATURES[name]['requires']:
            if required not in selected:
                UI.warn(
                    f'«{FEATURES[name]["label"]}» добавлена вместе с '
                    f'«{FEATURES[required]["label"]}».'
                )
                selected.add(required)

    overrides = {name: name in selected for name in FEATURE_ORDER}
    return resolve_features(DEFAULT_PRESET, overrides, auth)


def write_feature_files(features):
    """Кладёт служебный файл со списком компонентов проекта."""
    if 'ruff' not in features:
        return
    source = SCAFFOLD_DIR / 'features' / 'ruff' / 'ruff.toml'
    if not source.is_file():
        fail('В scaffold отсутствует features/ruff/ruff.toml.')
    shutil.copy2(source, BASE_DIR / 'ruff.toml')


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


def run_command(
    command,
    cwd=None,
    env=None,
    capture=False,
    check=True,
    quiet=False,
    status=None,
):
    if env is None:
        env = os.environ.copy()
    env.setdefault('PYTHONUTF8', '1')
    env.setdefault('PYTHONIOENCODING', 'utf-8')
    env.setdefault('PIP_DISABLE_PIP_VERSION_CHECK', '1')

    spinner = None
    if not quiet:
        if UI.verbose:
            UI.command(command)
            if status:
                UI.action(status)
        elif status:
            if capture:
                spinner = UI.spinner(status)
                spinner.start()
            else:
                UI.action(status)
        else:
            UI.command(command)
    sys.stdout.flush()

    try:
        result = subprocess.run(
            [str(part) for part in command],
            cwd=str(cwd) if cwd else None,
            env=env,
            check=check,
            capture_output=capture,
            text=True,
            encoding='utf-8',
            errors='replace',
        )
    except subprocess.CalledProcessError as exc:
        if spinner is not None:
            spinner.stop()
            spinner = None
        if capture:
            UI.dump_output(exc.stdout, exc.stderr)
        raise
    except OSError as exc:
        if spinner is not None:
            spinner.stop()
            spinner = None
        fail(f'Не удалось запустить команду: {exc}')
    finally:
        if spinner is not None:
            spinner.stop()
    return result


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
    result = run_command(
        [sys.executable, '-m', 'venv', ENV_DIR],
        capture=not UI.verbose,
        check=False,
        status=f'Создаю виртуальное окружение (python -m venv): {ENV_DIR}',
    )
    if result.returncode != 0:
        UI.warn('python -m venv не сработал — переключаюсь на резервный способ.')
        if UI.verbose:
            UI.dump_output(result.stdout, result.stderr)
        return False
    if env_usable(venv_python()):
        return True
    UI.warn('python -m venv создал env, но pip в окружении недоступен.')
    return False


def create_env_with_virtualenv_pyz():
    pyz = find_virtualenv_pyz()
    if pyz is None:
        UI.warn('virtualenv.pyz не найден — резервный способ недоступен.')
        return False

    if ENV_DIR.exists():
        remove_env_dir()

    result = run_command(
        [sys.executable, str(pyz), str(ENV_DIR)],
        capture=not UI.verbose,
        check=False,
        status=f'Создаю виртуальное окружение (virtualenv.pyz): {ENV_DIR}',
    )
    if result.returncode != 0:
        UI.warn('virtualenv.pyz не сработал.')
        UI.dump_output(result.stdout, result.stderr)
        return False
    if env_usable(venv_python()):
        return True
    UI.warn('virtualenv.pyz создал env, но pip в окружении недоступен.')
    return False


def create_env():
    if create_env_with_venv():
        return True
    UI.warn('Пробую резервный способ через virtualenv.pyz...')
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
            UI.info(f'Использую существующее окружение: {ENV_DIR}')
            return python_exe
        UI.warn(
            'Папка env существует, но не похожа на рабочее окружение '
            '(нет python или pip).'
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


def write_requirements(django_version, features=()):
    template_path = scaffold_base(features) / 'requirements.txt'
    template = template_path.read_text(encoding='utf-8')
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

    extra = feature_requirements(features)
    if extra:
        updated.extend(extra)

    requirements_path = BASE_DIR / 'requirements.txt'
    requirements_path.write_text('\n'.join(updated) + '\n', encoding='utf-8')
    suffix = ''
    if features and not is_plain(features):
        suffix = f' (+{describe_features(features)})'
    UI.info(f'requirements.txt: Django {django_version}{suffix}')
    return requirements_path


def install_requirements(python_exe, requirements_path):
    UI.hint('Установка зависимостей может занять несколько минут.')
    attempts = (
        ('--timeout', '60', '--retries', '5'),
        ('--timeout', '120', '--retries', '10'),
    )
    last_error = None
    for attempt, pip_args in enumerate(attempts, start=1):
        if attempt > 1:
            UI.warn('Повторяю установку с увеличенными таймаутами...')
            time.sleep(2)
        try:
            run_command(
                [
                    python_exe,
                    '-m',
                    'pip',
                    'install',
                    '-r',
                    requirements_path,
                    *pip_args,
                ],
                cwd=BASE_DIR,
                env=venv_environment(),
                capture=not UI.verbose,
                status='Устанавливаю зависимости (pip)',
            )
            return
        except subprocess.CalledProcessError as exc:
            last_error = exc

    UI.error(
        'Не удалось установить зависимости: PyPI недоступен или отвечает '
        'слишком медленно.'
    )
    UI.hint(
        'Проверьте сеть или прокси. Если PyPI доступен через зеркало, '
        'задайте PIP_INDEX_URL.'
    )
    UI.hint(
        'Можно повторить вручную: '
        f'{venv_python()} -m pip install --timeout 120 --retries 10 '
        f'-r {requirements_path}'
    )
    raise SystemExit(last_error.returncode or 1)


def create_startproject(project_name, python_exe):
    SRC_DIR.mkdir(parents=True, exist_ok=False)
    django_admin = venv_django_admin()
    if django_admin.exists():
        command = [django_admin, 'startproject', project_name, '.']
    else:
        command = [python_exe, '-m', 'django', 'startproject', project_name, '.']
    run_command(
        command,
        cwd=SRC_DIR,
        env=venv_environment(),
        capture=not UI.verbose,
        status=f'Создаю Django-проект {project_name}',
    )


def scaffold_base(features):
    """Каталог scaffold с нужной базой: полной или «чистым Django»."""
    if is_plain(features):
        return SCAFFOLD_DIR / 'plain'
    return SCAFFOLD_DIR


def copy_scaffold(project_name, quiet=False, features=()):
    base = scaffold_base(features)
    scaffold_src = base / 'src'
    features = set(features)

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

    gitignore = base / '.gitignore'
    if gitignore.is_file():
        shutil.copy2(gitignore, BASE_DIR / '.gitignore')

    readme = base / 'README.md'
    if readme.is_file() and not (BASE_DIR / 'README.md').exists():
        shutil.copy2(readme, BASE_DIR / 'README.md')

    if not is_plain(features):
        apply_features(features)


def apply_features(features):
    """Копирует в проект файлы выбранных фич из scaffold/features/."""
    features = set(features)
    features_dir = SCAFFOLD_DIR / 'features'
    with_tests = 'tests' in features
    for name in features:
        if name == PLAIN_FEATURE:
            continue
        base = features_dir / name
        sources = [base / 'src']
        if with_tests:
            sources.append(base / 'tests' / 'src')
        for source in sources:
            if not source.is_dir():
                continue
            for item in source.iterdir():
                target = SRC_DIR / item.name
                if item.is_dir():
                    shutil.copytree(item, target, dirs_exist_ok=True)
                else:
                    shutil.copy2(item, target)


def render_markers(features):
    """Удаляет из файлов блоки, не относящиеся к выбранным фичам."""
    features = set(features)
    candidates = list(SRC_DIR.rglob('*'))
    candidates.extend(
        path
        for path in BASE_DIR.iterdir()
        if path.is_file() and path.suffix in MARKER_SUFFIXES
    )
    for path in candidates:
        if not path.is_file() or path.suffix not in MARKER_SUFFIXES:
            continue
        try:
            content = path.read_text(encoding='utf-8')
        except (UnicodeDecodeError, OSError):
            continue
        updated = strip_marker_blocks(content, features)
        if path.suffix == '.py':
            updated = normalize_blank_lines(updated)
        if updated != content:
            path.write_text(updated, encoding='utf-8')


def normalize_blank_lines(content):
    """Схлопывает лишние пустые строки, оставшиеся после маркеров."""
    lines = content.splitlines()
    result = []
    blanks = 0
    for line in lines:
        if line.strip():
            blanks = 0
            result.append(line)
            continue
        blanks += 1
        if blanks <= 2:
            result.append(line)
    text = '\n'.join(result).rstrip('\n') + '\n'
    return text


def strip_marker_blocks(content, features):
    """Убирает блоки между маркерами feature:NAME для выключенных фич."""
    result = []
    stack = []
    for line in content.splitlines(keepends=True):
        match = FEATURE_MARKER_RE.match(line.strip())
        if match:
            closing, name = match.group(1), match.group(2)
            if closing:
                if stack:
                    stack.pop()
            else:
                stack.append(name)
            continue
        if stack and stack[-1] not in features:
            continue
        result.append(line)
    return ''.join(result)


def replace_placeholders(project_name, features=()):
    site_name = project_name.replace('_', ' ').title()
    replacements = {
        PROJECT_NAME_PLACEHOLDER: project_name,
        SITE_NAME_PLACEHOLDER: site_name,
    }

    texts = list(SRC_DIR.rglob('*'))
    texts.extend(
        path
        for path in BASE_DIR.iterdir()
        if path.is_file() and path.name in ROOT_TEXT_FILES
    )

    for path in texts:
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

    render_markers(features)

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
    UI.info(f'Создан {env_path}')


def manage_command(
    python_exe,
    *args,
    capture=False,
    extra_env=None,
    check=True,
    quiet=False,
    status=None,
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
        status=status,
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
        UI.warn(f'Пароль не прошёл валидацию Django: {message}')
        UI.hint('Придумайте другой пароль.')
        password = ask_password()


def makemigrations(python_exe, auth=DEFAULT_AUTH, features=()):
    if is_plain(features):
        manage_command(
            python_exe,
            'migrate',
            '--noinput',
            capture=not UI.verbose,
            status='Применяю миграции',
        )
        return
    app = 'users' if auth == 'custom' else 'accounts'
    manage_command(
        python_exe,
        'makemigrations',
        app,
        '--noinput',
        capture=not UI.verbose,
        status='Создаю миграции',
    )
    manage_command(
        python_exe,
        'migrate',
        '--noinput',
        capture=not UI.verbose,
        status='Применяю миграции',
    )


def create_superuser(
    python_exe,
    email,
    password,
    auth=DEFAULT_AUTH,
    username=None,
    features=(),
):
    env = {
        'DJANGO_SUPERUSER_EMAIL': email,
        'DJANGO_SUPERUSER_PASSWORD': password,
    }
    if is_plain(features) or auth == 'standard':
        env['DJANGO_SUPERUSER_USERNAME'] = username or 'admin'
    manage_command(
        python_exe,
        'createsuperuser',
        '--noinput',
        extra_env=env,
        capture=not UI.verbose,
        status='Создаю суперпользователя',
    )


def run_checks(python_exe):
    manage_command(
        python_exe,
        'check',
        capture=not UI.verbose,
        status='Проверяю проект (manage.py check)',
    )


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
        UI.ok('Папка scaffold удалена.')
    else:
        UI.info('Папка scaffold оставлена.')


def print_summary(project_name, django_version, login, port, elapsed=None):
    activate = (
        r'env\Scripts\activate'
        if os.name == 'nt'
        else 'source env/bin/activate'
    )
    UI.section('Проект успешно создан')
    if elapsed is not None:
        UI.kv('Время', f'{elapsed:.1f} с')
    UI.kv('Каталог проекта', str(SRC_DIR))
    UI.kv('Пакет настроек', project_name)
    UI.kv('Django', django_version)
    UI.kv('Python', sys.version.split()[0])
    UI.kv('Окружение', str(ENV_DIR))
    UI.kv('Суперпользователь', login)
    UI.kv('.env', str(SRC_DIR / '.env'))
    UI.kv('Сайт', f'http://127.0.0.1:{port}/')
    UI.kv('Админ-панель', f'http://127.0.0.1:{port}/admin/')
    print()
    UI.bold('Ручной запуск:')
    UI.shell(activate)
    UI.shell('cd src')
    UI.shell(f'python manage.py runserver 127.0.0.1:{port}')
    UI.rule()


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

    UI.section('Запуск сервера разработки')
    UI.kv('URL', url)
    UI.hint('Остановить: Ctrl+C')

    try:
        process = subprocess.Popen(
            command,
            cwd=str(SRC_DIR),
            env=venv_environment(),
        )
    except OSError as exc:
        UI.error(f'Не удалось запустить runserver: {exc}')
        return

    try:
        ready = wait_for_server(process, '127.0.0.1', port)
        if ready and process.poll() is None:
            UI.ok('Сервер запущен.')
            if open_browser:
                try:
                    opened = webbrowser.open(url)
                except Exception:
                    opened = False
                if opened:
                    UI.info(f'Браузер открыт: {url}')
                else:
                    UI.warn(
                        'Не удалось открыть браузер автоматически. '
                        f'Откройте вручную: {url}'
                    )
            else:
                UI.info(f'Откройте в браузере: {url}')
        elif process.poll() is not None:
            UI.warn('Сервер завершился до открытия браузера. Смотрите вывод выше.')
        else:
            UI.warn(
                'Сервер не ответил за 15 секунд. '
                f'Откройте вручную: {url}'
            )

        process.wait()
    except KeyboardInterrupt:
        print()
        UI.warn('Останавливаю сервер...')
        terminate_process(process)
        UI.ok('Сервер остановлен.')
    finally:
        if process.poll() is None:
            terminate_process(process)


def main():
    configure_stdio()
    args = parse_args()
    UI.configure(plain=args.plain, verbose=args.verbose)
    started = time.monotonic()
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
    try:
        features = choose_features(
            args.preset,
            collect_feature_overrides(args),
            args.auth,
        )
    except ConfigError as exc:
        fail(str(exc))
    plain = is_plain(features)
    auth_mode = DEFAULT_AUTH
    for mode, data in AUTH_MODES.items():
        if data['feature'] in features:
            auth_mode = mode
            break

    UI.section('Суперпользователь')
    if plain:
        UI.info(
            'Режим «Чистый Django»: вход в админку по логину (username).'
        )
        username = ask_username()
        email = ask_email()
        login = f'{username} / {email}'
    elif auth_mode == 'standard':
        UI.info(
            'Режим «Стандартный Django»: вход по логину (username), '
            'e-mail используется только для писем.'
        )
        username = ask_username()
        email = ask_email()
        login = f'{username} / {email}'
    else:
        UI.info(
            'Режим «Кастомный users»: вход по e-mail.'
        )
        username = None
        email = ask_email()
        login = email
    password = ask_password()

    UI.section('Параметры генерации')
    UI.kv('Имя проекта', project_name)
    UI.kv('Django', django_choice['version'])
    UI.kv('Python', sys.version.split()[0])
    UI.kv('Состав', describe_features(features))
    if not plain:
        UI.kv('Авторизация', AUTH_MODES[auth_mode]['label'])
    if username:
        UI.kv('Логин SU', username)
    UI.kv('E-mail SU', email)
    UI.kv('Целевой каталог', str(BASE_DIR))
    UI.kv('Порт', str(args.port))
    UI.kv('Пароль', 'скрыт')

    if not ask_yes_no('Создать проект?', default=True):
        UI.warn('Генерация отменена.')
        return

    steps = Steps(9)

    steps.next('Виртуальное окружение')
    python_exe = prepare_venv()
    UI.ok('Виртуальное окружение готово')

    steps.next('Зависимости')
    requirements_path = write_requirements(
        django_choice['version'],
        features,
    )
    install_requirements(python_exe, requirements_path)
    UI.ok('Зависимости установлены')

    steps.next('Django-проект')
    create_startproject(project_name, python_exe)
    UI.ok(f'Пакет {project_name} создан')

    steps.next('Файлы заготовки')
    copy_scaffold(project_name, features=features)
    site_name = replace_placeholders(project_name, features)
    write_feature_files(features)
    UI.ok('Файлы scaffold скопированы')

    steps.next('Настройки и .env')
    write_env(site_name)
    UI.ok('Настройки и .env готовы')

    steps.next('Проверка пароля')
    password = ensure_valid_password(python_exe, password)
    UI.ok('Пароль прошёл валидацию Django')

    steps.next('Миграции')
    makemigrations(python_exe, auth_mode, features)
    UI.ok('Миграции применены')

    steps.next('Суперпользователь')
    create_superuser(
        python_exe,
        email,
        password,
        auth_mode,
        username,
        features,
    )
    UI.ok(f'Суперпользователь {login} создан')

    steps.next('Проверка проекта')
    run_checks(python_exe)
    UI.ok('manage.py check пройден')

    cleanup_scaffold()
    elapsed = time.monotonic() - started
    print_summary(
        project_name,
        django_choice['version'],
        login,
        args.port,
        elapsed=elapsed,
    )

    if args.no_runserver:
        UI.info('Сервер разработки не запущен (--no-runserver).')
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
        print()
        UI.error('Генерация прервана пользователем.')
        raise SystemExit(130)
    except EOFError:
        print()
        UI.error('Генерация прервана: ввод недоступен.')
        raise SystemExit(130)
    except subprocess.CalledProcessError as exc:
        UI.error(f'Команда завершилась с кодом {exc.returncode}.')
        raise SystemExit(exc.returncode or 1)
