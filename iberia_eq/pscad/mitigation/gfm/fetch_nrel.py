r"""Fetch the open NREL grid-forming / grid-following PSCAD models (R. W. Kenyon) for the comparison in NREL_COMPARISON.md.

usage: python -I iberia_eq/pscad/mitigation/gfm/fetch_nrel.py <new empty folder outside the repository>
Checks the SHA-256 and extracts only the PSCAD sources and the generated Fortran (for reading). The archive also holds a prebuilt .exe,
.bat and object files: these are never extracted. The model is free to use if the paper is cited (repository README) but has no licence
file, so it is not copied into this repository.
"""
import hashlib, io, os, sys, urllib.request, zipfile
SHA = "6ada771417ce8230b49e53ed414cdf0d99f6ba7556abe496566552c8ea2b88b4"
URL = ("https://raw.githubusercontent.com/NatLabRockies/PyPSCAD/4eaf301e45bf12488b10da36503bdaaf8ca623ca/"
       "GFM-GFL%20Models/Kenyon%20PSCAD%20GFL-GFM%20Models.zip")
out = os.path.realpath(sys.argv[1]); os.makedirs(out, exist_ok=True)
if os.listdir(out): sys.exit("folder is not empty")
b = urllib.request.urlopen(URL, timeout=60).read()
if hashlib.sha256(b).hexdigest() != SHA: sys.exit("checksum differs: the file has changed, do not use it")
n = 0
for i in zipfile.ZipFile(io.BytesIO(b)).infolist():
    p = os.path.realpath(os.path.join(out, i.filename))
    if i.is_dir() or not p.startswith(out + os.sep) or os.path.splitext(p)[1].lower() not in (".pscx", ".pslx", ".f"): continue
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(zipfile.ZipFile(io.BytesIO(b)).read(i)); n += 1
print(n, "files in", out)
