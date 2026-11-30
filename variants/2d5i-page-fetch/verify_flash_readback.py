"""플래시 전체 읽기 결과를 MCS·기존 백업과 바이트 단위로 비교한다."""
import argparse
import hashlib
import json
from pathlib import Path


def image_bytes(path):
    data = bytearray()
    upper = 0
    eof = False
    for line in path.read_text(encoding='ascii').splitlines():
        if not line.startswith(':') or eof:
            raise ValueError('Invalid Intel HEX record order')
        record = bytes.fromhex(line[1:])
        if len(record) < 5 or len(record) != record[0] + 5 or sum(record) % 256:
            raise ValueError('Invalid Intel HEX length/checksum')
        count, kind = record[0], record[3]
        address = int.from_bytes(record[1:3], 'big')
        payload = record[4:-1]
        if kind == 0:
            if upper + address != len(data):
                raise ValueError('Expected contiguous boot image starting at zero')
            data.extend(payload)
        elif kind == 4 and count == 2 and address == 0:
            upper = int.from_bytes(payload, 'big') << 16
        elif kind == 1 and count == 0 and address == 0:
            eof = True
        else:
            raise ValueError('Unsupported Intel HEX record')
    if not eof or not 0 < len(data) <= 33554432:
        raise ValueError('Missing EOF or invalid image size')
    return bytes(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mcs', type=Path)
    parser.add_argument('before', type=Path)
    parser.add_argument('after', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    expected = image_bytes(args.mcs)
    before, after = args.before.read_bytes(), args.after.read_bytes()
    if len(before) != 33554432 or len(after) != 33554432:
        raise ValueError('Both readbacks must cover the entire 32 MiB flash')
    if after[:len(expected)] != expected:
        raise ValueError('Flash content differs from new image')
    # Compare *every byte* beyond the image, including the final erase-sector tail.
    if after[len(expected):] != before[len(expected):]:
        raise ValueError('Flash contents outside the new image changed')
    result = dict(passed=True, image_bytes=len(expected), flash_bytes=len(after),
                  image_matches=True, all_bytes_outside_image_preserved=True,
                  artifacts={name: dict(path=str(path), bytes=path.stat().st_size,
                             sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                             for name, path in (('mcs', args.mcs), ('before', args.before), ('after', args.after))})
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('PASS FLASH_IMAGE_AND_ALL_OTHER_BYTES', len(expected), len(after))


if __name__ == '__main__':
    main()
