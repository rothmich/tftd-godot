from pathlib import Path
import zipfile
d=Path(__file__).resolve().parent
with zipfile.ZipFile(d/'payload.zip','w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for p in sorted((d/'stage').rglob('*')):
        if p.is_file(): z.write(p,p.relative_to(d/'stage').as_posix())
print((d/'payload.zip').stat().st_size)
