"""Build tiny, valid TrueType files for self-tests and unit tests.

The fonts have no outlines (empty glyf/loca are not needed by any reader here);
they carry exactly the tables the width model uses. PROTECTED FILE.
"""

from __future__ import annotations

import struct


def _checksum(data: bytes) -> int:
    data = data + b"\0" * (-len(data) % 4)
    return sum(struct.unpack(f">{len(data) // 4}I", data)) & 0xFFFFFFFF


def _cmap4(mapping: dict[int, int]) -> bytes:
    cps = sorted(c for c in mapping if c < 0xFFFF)
    segs = [(c, c, (mapping[c] - c) & 0xFFFF) for c in cps] + [(0xFFFF, 0xFFFF, 1)]
    n = len(segs)
    search = 2 * (1 << (n.bit_length() - 1))
    body = struct.pack(">HHHH", 2 * n, search, (n.bit_length() - 1), 2 * n - search)
    body += b"".join(struct.pack(">H", s[1]) for s in segs) + b"\0\0"
    body += b"".join(struct.pack(">H", s[0]) for s in segs)
    body += b"".join(struct.pack(">H", s[2]) for s in segs)
    body += b"\0\0" * n
    return struct.pack(">HHH", 4, 6 + len(body), 0) + body


def _cmap12(mapping: dict[int, int]) -> bytes:
    groups = b"".join(struct.pack(">III", c, c, g) for c, g in sorted(mapping.items()))
    n = len(mapping)
    return struct.pack(">HHIII", 12, 0, 16 + 12 * n, 0, n) + groups


def build_font(
    mapping: dict[int, int],
    advances: list[int],
    kern: dict[tuple[int, int], int] | None = None,
    *,
    units_per_em: int = 1000,
    ascender: int = 800,
    descender: int = -200,
    line_gap: int = 0,
    cmap_format: int = 4,
) -> bytes:
    """Return the bytes of a minimal TrueType font."""
    num_glyphs = len(advances)
    head = struct.pack(
        ">IIIIHHQQhhhhHHhhh",
        0x00010000, 0x00010000, 0, 0x5F0F3CF5, 0, units_per_em, 0, 0,
        0, descender, max(advances or [0]), ascender, 0, 8, 2, 0, 0,
    )
    hhea = struct.pack(
        ">IhhhHhhhhhhhhhhhH",
        0x00010000, ascender, descender, line_gap, max(advances or [0]),
        0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, num_glyphs,
    )
    maxp = struct.pack(">IH", 0x00005000, num_glyphs)
    os2 = bytearray(78)
    struct.pack_into(">H", os2, 0, 0)
    struct.pack_into(">hhhHH", os2, 68, ascender, descender, line_gap, ascender, -descender)
    sub = _cmap4(mapping) if cmap_format == 4 else _cmap12(mapping)
    pid_eid = (3, 1) if cmap_format == 4 else (3, 10)
    cmap = struct.pack(">HHHHI", 0, 1, pid_eid[0], pid_eid[1], 12) + sub
    hmtx = b"".join(struct.pack(">Hh", a, 0) for a in advances)
    tables = {
        "OS/2": bytes(os2), "cmap": cmap, "head": head, "hhea": hhea, "hmtx": hmtx, "maxp": maxp,
    }
    if kern:
        pairs = sorted(kern.items())
        n = len(pairs)
        body = struct.pack(">HHHH", n, 6, 0, 0) + b"".join(
            struct.pack(">HHh", a, b, v) for (a, b), v in pairs
        )
        sublen = 6 + len(body)
        tables["kern"] = struct.pack(">HH", 0, 1) + struct.pack(">HHH", 0, sublen, 0x0001) + body
    tags = sorted(tables)
    offset = 12 + 16 * len(tags)
    directory = struct.pack(">IHHHH", 0x00010000, len(tags), 0, 0, 0)
    blob = b""
    for tag in tags:
        data = tables[tag]
        directory += struct.pack(">4sIII", tag.encode("latin-1"), _checksum(data),
                                 offset, len(data))
        padded = data + b"\0" * (-len(data) % 4)
        blob += padded
        offset += len(padded)
    return directory + blob
