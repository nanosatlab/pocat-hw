#!/usr/bin/env python3
"""Extract component placements from a SolidWorks .SLDASM (2015+ container).

Used once to migrate the SolidWorks assembly to FreeCAD; kept so the numbers in
placements.json can be traced back to the original files (see git history for
the .SLDASM files themselves).

The container is a sequence of raw-deflate sections. Each starts with the
marker 14 00 06 00 08 00, followed by two u32s we ignore, the compressed size,
the uncompressed size and the name length; the name is nibble-swapped ASCII.
Inside the "Contents/Config-N" stream every component record carries its
transform after the bytes `02 00 ?? ?? 05 00 01 00 00 00 01`, then a flag:
  1 -> 9 doubles rotation (row-major, row-vector convention p' = p @ R + t),
       3 doubles translation [m], 1 double scale
  0 -> identity rotation, 3 doubles translation [m], 1 double scale
The instance name ("Part-3") precedes the record and the referenced
configuration name follows it, both as UTF-16LE strings.

Usage: sldasm_placements.py FILE.SLDASM [CONFIG_INDEX]   -> JSON on stdout
"""
import json
import re
import struct
import sys
import zlib

import numpy as np

SECTION = b"\x14\x00\x06\x00\x08\x00"
XFORM = re.compile(rb"\x02\x00..\x05\x00\x01\x00\x00\x00\x01", re.S)
UTF16 = re.compile(rb"(?:[\x20-\x7e]\x00){3,}")


def sections(data):
    for m in re.finditer(re.escape(SECTION), data):
        p = m.start()
        csize, _usize, nlen = struct.unpack_from("<III", data, p + 14)
        if nlen > 512 or csize > len(data):
            continue
        name = bytes(((b << 4) | (b >> 4)) & 0xFF for b in data[p + 26:p + 26 + nlen])
        if b"\x00" in name:
            continue
        try:
            yield name.decode("latin1"), zlib.decompress(data[p + 26 + nlen:p + 26 + nlen + csize], -15)
        except zlib.error:
            pass


def components(cfg):
    names = [(m.start(), m.group().decode("utf-16le")) for m in UTF16.finditer(cfg)]
    out = []
    for m in XFORM.finditer(cfg):
        p = m.end()
        flag = cfg[p]
        p += 1
        if flag == 1:
            v = struct.unpack_from("<13d", cfg, p)
            R, t, s = np.array(v[:9]).reshape(3, 3), v[9:12], v[12]
        elif flag == 0:
            v = struct.unpack_from("<4d", cfg, p)
            R, t, s = np.eye(3), v[:3], v[3]
        else:
            continue
        if abs(s - 1) > 1e-6 or not np.allclose(R @ R.T, np.eye(3), atol=1e-6):
            continue
        inst = [n for o, n in names if o < m.start() and re.search(r"-\d+$", n)]
        if not inst:
            continue
        model, _, idx = inst[-1].rpartition("-")
        config = next((n for o, n in names if o > m.start()), "")
        # configuration strings are followed by a length byte that may be printable
        config = re.sub(r"(?<=[\w)])[^\w)]$|(?<=\d)[A-Za-z]$", "", config)
        if "(" not in config:
            config = config.rstrip(")")
        out.append(dict(instance=inst[-1], model=model, config=config,
                        R=np.round(R, 12).tolist(), t_mm=[round(x * 1000, 6) for x in t]))
    return out


def main():
    data = open(sys.argv[1], "rb").read()
    want = sys.argv[2] if len(sys.argv) > 2 else None
    cfgs = {n: d for n, d in sections(data) if re.fullmatch(r"Contents/Config-\d+", n)}
    name = f"Contents/Config-{want}" if want else sorted(cfgs)[0]
    json.dump(components(cfgs[name]), sys.stdout, indent=1)


if __name__ == "__main__":
    main()
