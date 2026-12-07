import sys, zipfile, re, shutil
src = sys.argv[1]; tmp = src + ".tmp"
with zipfile.ZipFile(src) as zi, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        data = zi.read(it.filename)
        if it.filename in ("Metadata/model_settings.config", "Metadata/slice_info.config", "3D/3dmodel.model"):
            s = data.decode()
            s = re.sub(r'(key="name" value="|name=")(A35|A45|B55|B65)\.stl"', r'\1\2"', s)
            data = s.encode()
        zo.writestr(it, data)
shutil.move(tmp, src); print("renamed in", src)
