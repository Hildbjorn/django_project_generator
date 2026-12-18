#!/usr/bin/env python3
"""
Сборка единого .pyz-файла генератора.

Получает dist/cdp.pyz, внутри которого находятся:
- __main__.py (create_project.py);
- scaffold/;
- virtualenv.pyz;
- README.md.

Скрипт использует только стандартную библиотеку Python.
"""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import zipapp
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DIST_DIR = BASE_DIR / 'dist'
TARGET = DIST_DIR / 'cdp.pyz'

IGNORE = shutil.ignore_patterns(
    '__pycache__',
    '*.pyc',
    '*.pyo',
    '.DS_Store',
    '.ruff_cache',
)


def fail(message):
    print(f'\nОШИБКА: {message}', file=sys.stderr)
    raise SystemExit(1)


def check_sources():
    required = (
        BASE_DIR / 'create_project.py',
        BASE_DIR / 'scaffold' / 'src' / 'project_package',
        BASE_DIR / 'scaffold' / 'requirements.txt',
        BASE_DIR / 'virtualenv.pyz',
    )
    for path in required:
        if not path.exists():
            fail(f'Не найден обязательный файл или каталог: {path}')


def prepare_staging(staging_dir):
    shutil.copy2(BASE_DIR / 'create_project.py', staging_dir / '__main__.py')
    shutil.copytree(
        BASE_DIR / 'scaffold',
        staging_dir / 'scaffold',
        ignore=IGNORE,
    )
    shutil.copy2(BASE_DIR / 'virtualenv.pyz', staging_dir / 'virtualenv.pyz')

    readme = BASE_DIR / 'README.md'
    if readme.is_file():
        shutil.copy2(readme, staging_dir / 'README.md')


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    check_sources()
    DIST_DIR.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix='django_project_generator_build_') as tmp:
        staging_dir = Path(tmp) / 'app'
        staging_dir.mkdir()
        prepare_staging(staging_dir)

        if TARGET.exists():
            TARGET.unlink()

        zipapp.create_archive(
            staging_dir,
            TARGET,
            interpreter='/usr/bin/env python3',
            compressed=True,
        )

    if os.name != 'nt':
        os.chmod(TARGET, 0o755)

    size_mib = TARGET.stat().st_size / 1024 / 1024
    print(f'Собран файл: {TARGET}')
    print(f'Размер      : {size_mib:.2f} МиБ')
    print(f'SHA256      : {sha256(TARGET)}')
    print('\nПроверяю собранный файл...', flush=True)
    subprocess.run(
        [sys.executable, str(TARGET), '--self-test'],
        check=True,
        text=True,
        encoding='utf-8',
        errors='replace',
    )


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\nСборка прервана пользователем.', file=sys.stderr)
        raise SystemExit(130)
    except subprocess.CalledProcessError as exc:
        print(
            f'\nОШИБКА: проверка собранного файла завершилась с кодом '
            f'{exc.returncode}.',
            file=sys.stderr,
        )
        raise SystemExit(exc.returncode or 1)
