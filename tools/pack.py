"""Inject Flights_Performance.Report into a .pbix (the data model inside the .pbix is kept as is)."""
import sys, os, zipfile
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); rep = os.path.join(root, "Flights_Performance.Report")
pbix = sys.argv[1]; tmp = pbix + ".tmp"
with zipfile.ZipFile(pbix) as zi, zipfile.ZipFile(tmp, "w") as zo:
    for i in zi.infolist():
        if i.filename.startswith("Report/") or i.filename == "SecurityBindings": continue
        b = zi.read(i)
        if i.filename == "[Content_Types].xml":
            b = b.decode("utf-8-sig").replace('<Override PartName="/SecurityBindings" ContentType="" />', "")
            if 'Extension="png"' not in b: b = b.replace('<Default Extension="json"', '<Default Extension="png" ContentType="" /><Default Extension="json"')
            b = b.encode("utf-8-sig")
        zo.writestr(i.filename, b, i.compress_type)
    for d, _, fs in [w for sub in ("definition", "StaticResources") for w in os.walk(os.path.join(rep, sub))]:
        for f in fs:
            p = os.path.join(d, f); zo.write(p, "Report/" + os.path.relpath(p, rep).replace(os.sep, "/"), zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(tmp) as z: assert z.testzip() is None
os.replace(tmp, pbix); print("packed", pbix, os.path.getsize(pbix))
