"""Build a local page index of the English finding aids, not a substitute for scans."""
from transcribe import raw,write
import pymupdf,re
path=raw/'volumes'
for file in path.glob('*.pdf'):
    if not file.read_bytes()[-100:].strip().endswith(b'%%EOF'):
        continue
    cache=file.with_suffix('.txt')
    if not cache.exists():
        with pymupdf.open(file) as doc:
            cache.write_text('\f'.join(p.get_text() for p in doc),encoding='utf8')
    pages=cache.read_text(encoding='utf8').split('\f')
    print(file,len(pages),pages[0][:170],pages[50][:160])
