# -*- coding: utf-8 -*-
"""veri/ icindeki .7z arsivlerini ayni klasore acar. Kullanim: python -I kod/00_ac.py <veri_dizini>"""
import sys, pathlib, py7zr

d = pathlib.Path(sys.argv[1]).resolve()
for ar in sorted(d.glob("*.7z")):
    hedef = d / ar.name[:-3]
    if hedef.exists():
        print(f"atlandi (zaten var): {hedef.name}")
        continue
    print(f"aciliyor: {ar.name} ({ar.stat().st_size/1e6:,.0f} MB)", flush=True)
    with py7zr.SevenZipFile(ar, "r") as z:
        z.extractall(path=d)
    print(f"  -> {hedef.name} ({hedef.stat().st_size/1e6:,.0f} MB)" if hedef.exists() else "  -> bitti", flush=True)
print("hepsi bitti")
