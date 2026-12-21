"""Read tokenizer.chat_template from the header of a remote GGUF (first 64 MB only).

    python fetch_chat_template.py <gguf url> <out.jinja>
"""
import struct, sys, urllib.request

b = urllib.request.urlopen(urllib.request.Request(sys.argv[1], headers={"Range": "bytes=0-67108863"})).read()
p = [0]
def rd(fmt):
    s = struct.calcsize("<" + fmt); v = struct.unpack_from("<" + fmt, b, p[0]); p[0] += s; return v
def rs():
    (n,) = rd("Q"); v = b[p[0]:p[0] + n]; p[0] += n; return v
SZ = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}
assert b[:4] == b"GGUF"
p[0] = 8
nt, nkv = rd("QQ")
for _ in range(nkv):
    k = rs().decode(); (t,) = rd("I")
    if t == 8:
        v = rs()
        if k == "tokenizer.chat_template":
            open(sys.argv[2], "wb").write(v); print("chat_template", len(v), "bytes"); break
    elif t == 9:
        (at,) = rd("I"); (n,) = rd("Q")
        if at == 8:
            for _ in range(n): rs()
        else:
            p[0] += struct.calcsize(SZ[at]) * n
    else:
        rd(SZ[t])
else:
    print("no chat_template in the header")
