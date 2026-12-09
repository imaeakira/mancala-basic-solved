# 到達できる局面の一覧（docs/format.md 追補 v1.1 の reach/nXX/AXX_BXX.u64）から、層ごとの個数と指紋を出す。
# 指紋は reach_count.cpp と同じ式：((A*64+B)<<40 | 番号) を splitmix64 で混ぜた値の和と XOR（mod 2^64）。
# 使い方: python reach_hash.py <reach のフォルダー>   出力: n count hsum hxor（各ファイルの昇順・重複なしも確かめる）
import os, re, sys
import numpy as np

def mix(z):
    z = z + np.uint64(0x9e3779b97f4a7c15)
    z = (z ^ (z >> np.uint64(30))) * np.uint64(0xbf58476d1ce4e5b9)
    z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94d049bb133111eb)
    return z ^ (z >> np.uint64(31))

def main(root):
    np.seterr(over='ignore')
    print('n\tcount\thsum\thxor')
    bad = 0
    for d in sorted(os.listdir(root), reverse=True):
        m = re.fullmatch(r'n(\d\d)', d)
        if not m:
            continue
        n = int(m.group(1))
        hs = 0; hx = 0; cnt = 0
        for f in sorted(os.listdir(os.path.join(root, d))):
            mm = re.fullmatch(r'A(\d\d)_B(\d\d)\.u64', f)
            if not mm:
                continue
            A, B = int(mm.group(1)), int(mm.group(2))
            if A + B != n:
                print('WRONG_LAYER', d, f); bad += 1
            a = np.fromfile(os.path.join(root, d, f), dtype='<u8')
            if a.size > 1 and not bool(np.all(a[1:] > a[:-1])):
                print('NOT_STRICTLY_ASCENDING', d, f); bad += 1
            v = mix((np.uint64(A * 64 + B) << np.uint64(40)) | a)
            hs = (hs + int(np.add.reduce(v, dtype=np.uint64))) % (1 << 64)
            hx ^= int(np.bitwise_xor.reduce(v)) if v.size else 0
            cnt += int(a.size)
        print(f'{n}\t{cnt}\t{hs:016x}\t{hx:016x}')
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
