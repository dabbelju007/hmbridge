from __future__ import annotations

import gzip
import io
import tarfile
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
ADDON_SOURCE = REPOSITORY_ROOT / "addon"
DIST_DIRECTORY = REPOSITORY_ROOT / "dist"

FILES: tuple[tuple[str, int], ...] = (
    ("VERSION", 0o644),
    ("update_script", 0o755),
    ("hmbridge", 0o755),
    ("payload/hmbridge-smoke.sh", 0o755),
)


def read_file(path: Path) -> bytes:
    data = path.read_bytes()

    # Linux-Skripte zuverlässig auf LF normalisieren.
    if path.name in {"update_script", "hmbridge"} or path.suffix == ".sh":
        data = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")

    return data


def add_directory(archive: tarfile.TarFile, name: str) -> None:
    info = tarfile.TarInfo(name=name)
    info.type = tarfile.DIRTYPE
    info.mode = 0o755
    info.uid = 0
    info.gid = 0
    info.uname = "root"
    info.gname = "root"
    info.mtime = 0
    archive.addfile(info)


def add_file(
    archive: tarfile.TarFile,
    source: Path,
    archive_name: str,
    mode: int,
) -> None:
    data = read_file(source)

    info = tarfile.TarInfo(name=archive_name)
    info.size = len(data)
    info.mode = mode
    info.uid = 0
    info.gid = 0
    info.uname = "root"
    info.gname = "root"
    info.mtime = 0

    archive.addfile(info, io.BytesIO(data))


def main() -> None:
    version_file = ADDON_SOURCE / "VERSION"

    if not version_file.is_file():
        raise FileNotFoundError(f"Missing file: {version_file}")

    version = version_file.read_text(encoding="utf-8").strip()
    if not version:
        raise ValueError("VERSION must not be empty")

    for relative_name, _mode in FILES:
        source = ADDON_SOURCE / relative_name
        if not source.is_file():
            raise FileNotFoundError(f"Missing file: {source}")

    DIST_DIRECTORY.mkdir(parents=True, exist_ok=True)
    output_file = DIST_DIRECTORY / f"hmbridge-{version}.tar.gz"

    with output_file.open("wb") as raw_output:
        with gzip.GzipFile(
            filename="",
            mode="wb",
            fileobj=raw_output,
            mtime=0,
        ) as gzip_output:
            with tarfile.open(
                fileobj=gzip_output,
                mode="w",
                format=tarfile.USTAR_FORMAT,
            ) as archive:
                add_file(
                    archive,
                    ADDON_SOURCE / "VERSION",
                    "VERSION",
                    0o644,
                )
                add_file(
                    archive,
                    ADDON_SOURCE / "update_script",
                    "update_script",
                    0o755,
                )
                add_file(
                    archive,
                    ADDON_SOURCE / "hmbridge",
                    "hmbridge",
                    0o755,
                )
                add_directory(archive, "payload/")
                add_file(
                    archive,
                    ADDON_SOURCE / "payload/hmbridge-smoke.sh",
                    "payload/hmbridge-smoke.sh",
                    0o755,
                )

    print("Created CCU add-on package:")
    print(output_file)


if __name__ == "__main__":
    main()