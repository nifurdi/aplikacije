import struct, hashlib, sys
from cryptography.hazmat.primitives.serialization import pkcs12, Encoding, PublicFormat
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives import hashes
src, dst, ks, pw = sys.argv[1:5]
key, cert, _ = pkcs12.load_key_and_certificates(open(ks,'rb').read(), pw.encode())
apk = open(src,'rb').read()
eocd = apk.rfind(b'PK\x05\x06'); cd_off = struct.unpack_from('<I', apk, eocd+16)[0]
assert apk[cd_off-16:cd_off] != b'APK Sig Block 42'
entries, cd, eo = apk[:cd_off], apk[cd_off:eocd], bytearray(apk[eocd:])
lp = lambda b: struct.pack('<I', len(b)) + b
def chunks_digest(parts):
    ds=[]
    for p in parts:
        for i in range(0, len(p), 1<<20):
            c=p[i:i+(1<<20)]; ds.append(hashlib.sha256(b'\xa5'+struct.pack('<I',len(c))+c).digest())
    return hashlib.sha256(b'\x5a'+struct.pack('<I',len(ds))+b''.join(ds)).digest()
eo_d = bytearray(eo); struct.pack_into('<I', eo_d, 16, cd_off)
digest = chunks_digest([entries, cd, bytes(eo_d)])
ALG=0x0103
signed_data = lp(lp(struct.pack('<I',ALG)+lp(digest))) + lp(lp(cert.public_bytes(Encoding.DER))) + lp(b'')
sig = key.sign(signed_data, padding.PKCS1v15(), hashes.SHA256())
signer = lp(signed_data) + lp(lp(struct.pack('<I',ALG)+lp(sig))) + lp(key.public_key().public_bytes(Encoding.DER, PublicFormat.SubjectPublicKeyInfo))
v2 = lp(lp(signer))
pair = struct.pack('<Q', 4+len(v2)) + struct.pack('<I',0x7109871a) + v2
size = len(pair) + 8 + 16
block = struct.pack('<Q', size) + pair + struct.pack('<Q', size) + b'APK Sig Block 42'
struct.pack_into('<I', eo, 16, cd_off + len(block))
open(dst,'wb').write(entries + block + cd + bytes(eo))
print('v2 signed', dst)
