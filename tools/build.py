"""Składa stronę z src/ do dist/index.html (jeden plik HTML z wbudowanymi danymi)."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / 'src'
DIST = ROOT / 'dist'
DATA_FILES = ['data1.js', 'data2.js', 'data3.js']
MARKER = '/*__DATA__*/'

shell = (SRC / 'shell.html').read_text(encoding='utf-8')
if MARKER not in shell:
    sys.exit(f'Brak znacznika {MARKER} w src/shell.html')

data = '\n'.join((SRC / name).read_text(encoding='utf-8') for name in DATA_FILES)
if '</script' in data.lower():
    sys.exit('Dane nie mogą zawierać tekstu </script>')

DIST.mkdir(exist_ok=True)
out = DIST / 'index.html'
out.write_text(shell.replace(MARKER, data), encoding='utf-8')
print(f'{out.relative_to(ROOT)}: {out.stat().st_size} B')
