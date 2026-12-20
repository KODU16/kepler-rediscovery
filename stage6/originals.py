"""Cache page-separated OCR and inventory the user-supplied Dreyer scans."""
from pathlib import Path
import csv,hashlib
from transcribe import root,write
work=root/'results/stage6/originals'
work.mkdir(parents=True,exist_ok=True)
offsets={5:14,9:16,10:42,11:14,12:14,13:18}
def source(v):
    return root.parent/('第'+{5:'v',9:'ix',10:'x',11:'xi',12:'xii',13:'xiii'}[v]+'卷.pdf')
def pages(v):
    return (work/f'{v}.txt').read_text(encoding='utf8').split(chr(12))

if __name__=='__main__':
    import pymupdf
    inventory=[]
    for v in offsets:
        f=source(v)
        with pymupdf.open(f) as doc:
            texts=[p.get_text().strip() for p in doc]
            (work/f'{v}.txt').write_text(chr(12).join(texts),encoding='utf8')
            inventory.append(dict(volume=v,file=f.name,pages=len(texts),sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
    write('scans',inventory,work)
