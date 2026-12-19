"""Le nom des fichiers exportés dérive du titre du livre : il ne doit jamais sortir du dossier --out."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('export_book', ROOT / 'scripts' / 'export_book.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

HOSTILE_TITLES = [
    '../../etc/passwd',
    '..\\..\\Windows\\win.ini',
    '/etc/passwd',
    'C:\\temp\\x',
    '....//....//x',
    '..',
    '.',
    '',
    'a/../../b',
    'titre\x00.md',
]


@pytest.mark.parametrize('title', HOSTILE_TITLES)
def test_clean_filename_never_contains_separator_or_dotdot(title):
    name = module.clean_filename(title)
    assert name
    assert '/' not in name and '\\' not in name
    assert '..' not in name and '.' not in name
    assert '\x00' not in name and ':' not in name


@pytest.mark.parametrize('title', HOSTILE_TITLES)
def test_export_target_stays_inside_output_dir(title, tmp_path):
    out = (tmp_path / 'out').resolve()
    out.mkdir()
    for ext in ('md', 'docx', 'pdf'):
        target = (out / f'{module.clean_filename(title)}.{ext}').resolve()
        assert target.parent == out
