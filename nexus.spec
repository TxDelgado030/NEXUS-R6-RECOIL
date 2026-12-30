# Configuração do PyInstaller. Use scripts\gerar_exe.bat ou: pyinstaller nexus.spec
import sys
from pathlib import Path

root = Path(SPECPATH)

if not (root / "frontend" / "dist" / "index.html").exists():
    raise SystemExit("Compile a interface antes: cd frontend, npm ci, npm run build")

a = Analysis(
    [str(root / "desktop" / "launcher.py")],
    pathex=[str(root / "backend")],
    datas=[
        (str(root / "frontend" / "dist"), "frontend_dist"),
        (str(root / "backend" / "nexus" / "data"), "nexus/data"),
    ],
    hiddenimports=["onnxruntime"],
    excludes=["tkinter", "torch", "ultralytics", "matplotlib", "pytest", "onnx"],
)
exe = EXE(
    PYZ(a.pure),
    a.scripts,
    exclude_binaries=True,
    name="NexusR6",
    console=False,
    icon=str(root / "desktop" / "nexus.ico") if sys.platform == "win32" else None,
)
COLLECT(exe, a.binaries, a.datas, name="NexusR6")
