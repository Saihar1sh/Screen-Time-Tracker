"""Write a PyInstaller version-resource file.  Usage: python tools/make_version_file.py 0.7.0 build/version_info.txt"""
import sys
from pathlib import Path

ver = sys.argv[1]
out = Path(sys.argv[2])
parts = [int(x) for x in ver.split(".")][:3]
parts += [0] * (4 - len(parts))
t = tuple(parts)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={t}, prodvers={t}, mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', 'SHM Tools'),
      StringStruct('LegalCopyright', '(c) SHM Tools'),
      StringStruct('FileDescription', 'Screen Time HUD by SHM Tools'),
      StringStruct('FileVersion', '{ver}'),
      StringStruct('InternalName', 'ScreenTimeHUD'),
      StringStruct('OriginalFilename', 'ScreenTimeHUD.exe'),
      StringStruct('ProductName', 'Screen Time HUD'),
      StringStruct('ProductVersion', '{ver}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
""", encoding="utf-8")
print("wrote", out)
