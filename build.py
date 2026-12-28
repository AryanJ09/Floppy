#!/usr/bin/env python3
"""Rebuild floppy.skill and floppy-recall.skill from the skills folder. Run after any change in skills/."""
import pathlib
import zipfile

root = pathlib.Path(__file__).resolve().parent
for name in ("floppy", "floppy-recall"):
    with zipfile.ZipFile(root / f"{name}.skill", "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted((root / "skills" / name).rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts:
                info = zipfile.ZipInfo(f.relative_to(root / "skills").as_posix(), (2026, 1, 1, 0, 0, 0))
                info.external_attr = 0o644 << 16
                z.writestr(info, f.read_bytes(), zipfile.ZIP_DEFLATED)
    print("built", name + ".skill")
