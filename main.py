#!/usr/bin/env python3
"""Entry for make.fun: One Image: Dog Pretending It Never Touched the Sofa Cushion.

The artwork shows a golden retriever unveiling an exploded sofa cushion
like a museum curator presenting a prized installation: red velvet rope,
blank brass plaque, a halo of cushion fluff on its head, one paw raised
in a grand presenting gesture, and an expression of total innocence.
Running this program validates the image and writes it to
/output/entry.png for the judge.
"""

import os
import struct
import sys
import tempfile

TITLE = "The Curator Unveils His Installation"
EXPECTED_SIZE = (1024, 1024)
MAX_BYTES = 1024 * 1024  # the gate caps the artifact at 1 MiB


def artwork_path():
    """Locate artwork.jpg next to this script, wherever it is run from."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, "artwork.jpg")


def jpeg_dimensions(data):
    """Return (width, height) parsed from a JPEG's start-of-frame segment."""
    if len(data) < 4 or data[0:2] != b"\xff\xd8":
        raise ValueError("artwork is not a JPEG (missing SOI marker)")
    if data[-2:] != b"\xff\xd9":
        raise ValueError("artwork is truncated (missing EOI marker)")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError(f"corrupt JPEG segment at byte {pos}")
        marker = data[pos + 1]
        if marker in (0xC0, 0xC1, 0xC2):  # SOF0 / SOF1 / SOF2 carry the size
            height, width = struct.unpack(">HH", data[pos + 5 : pos + 9])
            return width, height
        seg_len = struct.unpack(">H", data[pos + 2 : pos + 4])[0]
        pos += 2 + seg_len
    raise ValueError("no start-of-frame segment found in artwork")


def load_validated_artwork(path):
    with open(path, "rb") as fh:
        data = fh.read()
    if len(data) > MAX_BYTES:
        raise ValueError(f"artwork is {len(data)} bytes, over the 1 MiB cap")
    size = jpeg_dimensions(data)
    if size != EXPECTED_SIZE:
        raise ValueError(f"artwork is {size[0]}x{size[1]}, expected 1024x1024")
    return data


def write_atomically(dest, data):
    """Write via a temp file in the same directory so readers never see a partial image."""
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(dest), suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.replace(tmp, dest)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def output_dir():
    try:
        os.makedirs("/output", exist_ok=True)
        return "/output"
    except OSError:
        fallback = os.path.join(os.getcwd(), "output")
        os.makedirs(fallback, exist_ok=True)
        return fallback


def main():
    src = artwork_path()
    if not os.path.isfile(src):
        print(f"missing artwork: {src}", file=sys.stderr)
        return 1
    try:
        data = load_validated_artwork(src)
    except ValueError as exc:
        print(f"invalid artwork: {exc}", file=sys.stderr)
        return 1
    dest = os.path.join(output_dir(), "entry.png")
    write_atomically(dest, data)
    print(f"{TITLE}: wrote {dest} ({len(data)} bytes, 1024x1024 JPEG)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
