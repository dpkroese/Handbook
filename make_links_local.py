from pathlib import Path

root = Path(__file__).parent

for d in root.iterdir():
    if not d.is_dir():
        continue
    f = d / "index.html"
    if not f.exists():
        continue
    s = f.read_text(encoding="utf-8", errors="ignore")
    prefix = f"https://people.smp.uq.edu.au/DirkKroese/montecarlohandbook/{d.name}/"
    print(prefix)
    t = s.replace(prefix, "./")
    if t != s:
        f.write_text(t, encoding="utf-8")
        print("Updated:", f)
    else:
        print("No change:", f)
