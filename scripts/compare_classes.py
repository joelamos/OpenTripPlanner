"""Compare the classes of two shaded jars: compare_classes.py <a.jar> <b.jar> <package/>...

Lists the classes in these packages whose files differ, and whether their instructions (javap -p -c, which leaves out
line numbers) differ, too. Exits with 1 if any do.
"""
import subprocess
import sys
import zipfile

a, b, *packages = sys.argv[1:]


def classes(jar):
    return {i.filename: i.CRC for i in zipfile.ZipFile(jar).infolist()
            if i.filename.endswith(".class") and i.filename.startswith(tuple(packages))}


def code(jar, name):
    out = subprocess.run(["javap", "-p", "-c", "-constants", "-cp", jar, name[:-6].replace("/", ".")],
                         check=True, capture_output=True, text=True).stdout
    assert "Code:" in out, name
    return out


ca, cb = classes(a), classes(b)
print(f"{len(ca)} and {len(cb)} classes, {len(ca.keys() ^ cb.keys())} only in one jar")
changed = [n for n in sorted(ca.keys() & cb.keys()) if ca[n] != cb[n]]
other = [n for n in changed if code(a, n) != code(b, n)]
for n in changed:
    print(n, "DIFFERENT INSTRUCTIONS" if n in other else "same instructions, other line numbers")
sys.exit(bool(other or ca.keys() ^ cb.keys()))
