"""Build the portable installer using only Python's standard library."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import workflow


def build(dest):
    workflow.payload()
    files = workflow.resources()
    files["workflow.py"] = (workflow.BASE / "workflow.py").read_bytes()
    files["__main__.py"] = b"import workflow\nraise SystemExit(workflow.cli())\n"
    dest.parent.mkdir(exist_ok=True, parents=True)
    with ZipFile(dest, "w") as z:
        for name, raw in sorted(files.items()):
            z.writestr(ZipInfo(name), raw.replace(b"\r\n", b"\n"), compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    archive = Path(__file__).resolve().parent / "dist" / "agent-workflow.pyz"
    build(archive)
    print(archive)
