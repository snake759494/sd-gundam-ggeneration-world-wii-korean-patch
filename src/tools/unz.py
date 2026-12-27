"""zip 안의 rvz를 큰 버퍼로 푼다(USB 하드에서 탐색 횟수를 줄이기 위함). CRC 확인 포함."""
import zipfile, sys, zlib, time, os
z = zipfile.ZipFile(sys.argv[1]); i = z.infolist()[0]
out = os.path.join(sys.argv[2], os.path.basename(i.filename)); BUF = 192 << 20
f = open(sys.argv[1], 'rb'); f.seek(i.header_offset + 26)
a, b = f.read(2), f.read(2); f.seek(int.from_bytes(a, 'little') + int.from_bytes(b, 'little'), 1)
left = i.compress_size; d = zlib.decompressobj(-15); crc = 0; n = 0; t = time.time()
with open(out + '.part', 'wb', buffering=0) as o:
    while left:
        c = f.read(min(BUF, left)); left -= len(c)
        x = d.decompress(c) if i.compress_type == 8 else c
        crc = zlib.crc32(x, crc); m = memoryview(x)
        while m: k = o.write(m); m = m[k:]
        n += len(x); print(n >> 20, 'MB', round(time.time() - t), 's', flush=True)
assert crc == i.CRC and n == i.file_size, 'CRC 불일치'
os.replace(out + '.part', out); print('완료', out)
