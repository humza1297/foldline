"""The runner's own minimal, struct-based font reader (independent of the engine).

Reads the table directory, head, hhea, maxp, OS/2, cmap (formats 0, 4, 6, 12),
hmtx and the legacy kern table (version 0, format 0 subtables). The width model
it implements is the one docs/interfaces.md fixes for the engine.
PROTECTED FILE.
"""

from __future__ import annotations

import dataclasses
import struct

CMAP_PREFERENCE = [(3, 10), (0, 6), (0, 4), (3, 1), (0, 3), (0, 2), (0, 1), (0, 0)]


class FontReadError(Exception):
    """The file is not a font this reader understands."""


@dataclasses.dataclass
class FontTables:
    tables: list[str]
    units_per_em: int
    num_glyphs: int
    hhea: dict[str, int]
    os2: dict[str, int] | None
    cmap: dict[int, int]
    advances: list[int]
    kern: dict[tuple[int, int], int]
    kern_note: str = ""

    def glyph(self, cp: int) -> int:
        return self.cmap.get(cp, 0)

    def advance(self, gid: int) -> int:
        if not self.advances:
            return 0
        return self.advances[gid] if gid < len(self.advances) else self.advances[-1]

    def width_units(self, text: str) -> int:
        gids = [self.glyph(ord(c)) for c in text]
        total = sum(self.advance(g) for g in gids)
        total += sum(self.kern.get((a, b), 0) for a, b in zip(gids, gids[1:]))
        return total

    def width_px(self, text: str, size: float) -> float:
        return self.width_units(text) * size / self.units_per_em


def _u16(d: bytes, o: int) -> int:
    return struct.unpack_from(">H", d, o)[0]


def _i16(d: bytes, o: int) -> int:
    return struct.unpack_from(">h", d, o)[0]


def _u32(d: bytes, o: int) -> int:
    return struct.unpack_from(">I", d, o)[0]


def _cmap_subtable(d: bytes, off: int) -> dict[int, int]:
    fmt = _u16(d, off)
    out: dict[int, int] = {}
    if fmt == 0:
        for c in range(256):
            g = d[off + 6 + c]
            if g:
                out[c] = g
    elif fmt == 4:
        seg_x2 = _u16(d, off + 6)
        n = seg_x2 // 2
        ends = off + 14
        starts = ends + seg_x2 + 2
        deltas = starts + seg_x2
        ranges = deltas + seg_x2
        for i in range(n):
            end = _u16(d, ends + 2 * i)
            start = _u16(d, starts + 2 * i)
            delta = _u16(d, deltas + 2 * i)
            ro_pos = ranges + 2 * i
            ro = _u16(d, ro_pos)
            if start > end:
                continue
            for c in range(start, end + 1):
                if c == 0xFFFF:
                    continue
                if ro == 0:
                    g = (c + delta) & 0xFFFF
                else:
                    g = _u16(d, ro_pos + ro + 2 * (c - start))
                    if g:
                        g = (g + delta) & 0xFFFF
                if g:
                    out[c] = g
    elif fmt == 6:
        first = _u16(d, off + 6)
        count = _u16(d, off + 8)
        for i in range(count):
            g = _u16(d, off + 10 + 2 * i)
            if g:
                out[first + i] = g
    elif fmt == 12:
        n = _u32(d, off + 12)
        for i in range(n):
            start, end, g0 = struct.unpack_from(">III", d, off + 16 + 12 * i)
            if end - start > 0x110000:
                raise FontReadError("cmap format 12 group too large")
            for c in range(start, end + 1):
                g = g0 + (c - start)
                if g:
                    out[c] = g
    else:
        raise FontReadError(f"cmap format {fmt} not supported by the runner")
    return out


def read_font(data: bytes) -> FontTables:
    try:
        return _read_font(data)
    except (struct.error, IndexError) as exc:
        raise FontReadError(f"truncated or corrupt font: {exc}") from exc


def _read_font(d: bytes) -> FontTables:
    if d[:4] == b"ttcf":
        raise FontReadError("font collections are not supported")
    if d[:4] not in (b"\x00\x01\x00\x00", b"true", b"OTTO"):
        raise FontReadError("not an sfnt font")
    num = _u16(d, 4)
    tabs: dict[str, tuple[int, int]] = {}
    for i in range(num):
        rec = 12 + 16 * i
        tag = d[rec:rec + 4].decode("latin-1")
        off, length = _u32(d, rec + 8), _u32(d, rec + 12)
        if off + length > len(d):
            raise FontReadError(f"table {tag} extends past the end of the file")
        tabs[tag] = (off, length)
    for need in ("head", "hhea", "maxp", "cmap", "hmtx"):
        if need not in tabs:
            raise FontReadError(f"required table {need} missing")

    def tab(tag: str) -> bytes:
        off, length = tabs[tag]
        return d[off:off + length]

    head = tab("head")
    upem = _u16(head, 18)
    if not 16 <= upem <= 16384:
        raise FontReadError(f"unitsPerEm {upem} out of range")
    hhea = tab("hhea")
    hh = {
        "ascender": _i16(hhea, 4),
        "descender": _i16(hhea, 6),
        "line_gap": _i16(hhea, 8),
        "number_of_hmetrics": _u16(hhea, 34),
    }
    num_glyphs = _u16(tab("maxp"), 4)
    os2 = None
    if "OS/2" in tabs and tabs["OS/2"][1] >= 78:
        o = tab("OS/2")
        os2 = {
            "typo_ascender": _i16(o, 68),
            "typo_descender": _i16(o, 70),
            "typo_line_gap": _i16(o, 72),
            "win_ascent": _u16(o, 74),
            "win_descent": _u16(o, 76),
            "use_typo_metrics": int(bool(_u16(o, 62) & 0x80)),
        }
    cmap_t = tab("cmap")
    subtables = {}
    for i in range(_u16(cmap_t, 2)):
        pid, eid, off = struct.unpack_from(">HHI", cmap_t, 4 + 8 * i)
        subtables[(pid, eid)] = off
    cmap = None
    for key in CMAP_PREFERENCE:
        if key in subtables:
            try:
                cmap = _cmap_subtable(cmap_t, subtables[key])
                break
            except FontReadError:
                continue
    if cmap is None:
        raise FontReadError("no supported Unicode cmap subtable")
    nhm = hh["number_of_hmetrics"]
    if nhm == 0 or nhm > num_glyphs:
        raise FontReadError("numberOfHMetrics out of range")
    hmtx = tab("hmtx")
    advances = [_u16(hmtx, 4 * i) for i in range(nhm)]
    advances += [advances[-1]] * (num_glyphs - nhm)
    kern: dict[tuple[int, int], int] = {}
    note = "no kern table"
    if "kern" in tabs:
        k = tab("kern")
        if _u16(k, 0) != 0:
            note = "kern table is the Apple version 1 format (ignored)"
        else:
            note = "kern table version 0"
            off = 4
            for _ in range(_u16(k, 2)):
                length, coverage = _u16(k, off + 2), _u16(k, off + 4)
                fmt = coverage >> 8
                if fmt == 0 and coverage & 1 and not coverage & 0x6:
                    pairs: dict[tuple[int, int], int] = {}
                    for j in range(_u16(k, off + 6)):
                        left, right, value = struct.unpack_from(">HHh", k, off + 14 + 6 * j)
                        pairs[(left, right)] = value
                    if coverage & 0x8:
                        kern = dict(pairs)
                    else:
                        for key, value in pairs.items():
                            kern[key] = kern.get(key, 0) + value
                off += length
    return FontTables(
        tables=sorted(tabs), units_per_em=upem, num_glyphs=num_glyphs, hhea=hh, os2=os2,
        cmap=cmap, advances=advances, kern=kern, kern_note=note,
    )
