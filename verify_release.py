"""Assemble precisely the approved public website. Python standard library only."""

import hashlib
import io
import json
import stat
import zipfile
from pathlib import Path, PurePosixPath

root = Path(__file__).resolve().parent
manifest = json.loads((root / "release-manifest.json").read_text())
chunks = []
for part in manifest["parts"]:
    name = part["name"]
    assert PurePosixPath(name).name == name and name.startswith("release-2.0.zip.part")
    raw = (root / name).read_bytes()
    assert len(raw) == part["bytes"]
    assert hashlib.sha256(raw).hexdigest() == part["sha256"]
    chunks.append(raw)
archive = b"".join(chunks)
assert hashlib.sha256(archive).hexdigest() == manifest["archiveSha256"]
target = root / "_site"
assert not target.exists(), "Use a fresh build directory"
with zipfile.ZipFile(io.BytesIO(archive)) as source:
    assert len(source.namelist()) == len(set(source.namelist()))
    assert set(source.namelist()) == set(manifest["files"])
    for info in source.infolist():
        relative = PurePosixPath(info.filename)
        assert not relative.is_absolute() and ".." not in relative.parts
        assert not stat.S_ISLNK(info.external_attr >> 16)
        assert relative.name not in {"Предпросмотр.html", "Вики (Тест).html"}
        raw = source.read(info)
        expected = manifest["files"][info.filename]
        assert len(raw) == expected["bytes"]
        assert hashlib.sha256(raw).hexdigest() == expected["sha256"]
        output = target.joinpath(*relative.parts)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(raw)
assert (target / "index.html").is_file()
print("Verified public website:", len(manifest["files"]), "files; version", manifest["version"])
