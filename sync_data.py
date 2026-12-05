"""Pack or unpack the data bundle without deleting files (the Mac's sandboxed shell can't delete).

  python3 sync_data.py pack   <folder>   # writes <folder>/two-coach-data.zip from data/ dash/ raw/
  python3 sync_data.py unpack <folder>   # overwrites data/ dash/ raw/ in place from that zip
"""
import os, sys, zipfile

mode, root = sys.argv[1], sys.argv[2]
os.chdir(root)
if mode == "pack":
    with open("two-coach-data.zip", "wb") as fh, zipfile.ZipFile(fh, "w", zipfile.ZIP_DEFLATED) as z:
        for top in ("data", "dash", "raw"):
            for d, _, files in os.walk(top):
                for f in sorted(files):
                    z.write(os.path.join(d, f))
    print("packed", root)
else:
    z, n = zipfile.ZipFile("two-coach-data.zip"), 0
    for m in z.infolist():
        if m.is_dir():
            continue
        os.makedirs(os.path.dirname(m.filename), exist_ok=True)
        with open(m.filename, "wb") as out:  # truncate and rewrite: no delete needed
            out.write(z.read(m))
        n += 1
    print(n, "files unpacked")
