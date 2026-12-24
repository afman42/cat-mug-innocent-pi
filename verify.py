"""Independent PNG integrity and output-contract check; no dependencies."""
import struct
import zlib
from pathlib import Path


def validate(data):
    assert data[:8] == b'\x89PNG\r\n\x1a\n', 'Not PNG'
    assert len(data) < 1024 * 1024, 'PNG must be below 1 MiB'
    pos, kinds, compressed = 8, [], bytearray()
    while pos < len(data):
        length = struct.unpack_from('>I', data, pos)[0]
        kind = data[pos+4:pos+8]
        payload = data[pos+8:pos+8+length]
        crc = struct.unpack_from('>I', data, pos+8+length)[0]
        assert zlib.crc32(kind+payload) & 0xffffffff == crc, 'CRC mismatch'
        kinds.append(kind)
        if kind == b'IHDR':
            assert payload == struct.pack('>IIBBBBB', 1024, 1024, 8, 2, 0, 0, 0), 'Wrong image format'
        if kind == b'IDAT':
            compressed.extend(payload)
        pos += 12 + length
    assert pos == len(data) and kinds == [b'IHDR', b'IDAT', b'IEND'], 'Wrong chunks'
    raw = zlib.decompress(compressed)
    assert len(raw) == 1024 * (1024 * 3 + 1), 'Wrong raster size'
    assert all(raw[y*3073] == 0 for y in range(1024)), 'Wrong scanline filters'


if __name__ == '__main__':
    path = Path('out/entry.png')
    assert path.is_file(), 'Missing out/entry.png'
    data = path.read_bytes()
    validate(data)
    broken = bytearray(data)
    broken[50] ^= 1
    try:
        validate(broken)
    except (AssertionError, struct.error, zlib.error):
        pass
    else:
        raise AssertionError('Corrupt PNG accepted')
    print(f'PASS {len(data)} bytes')
