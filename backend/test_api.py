from datetime import date, timedelta
from app import app
TODAY = date.today().isoformat()
DUE = (date.today() + timedelta(days=14)).isoformat()
c=app.test_client()
def H(t): return {"Authorization":"Bearer "+t}
r=c.post('/api/auth/login',json={'nim':'petugas','password':'admin123'});assert r.status_code==200;tp=r.json['token']
r=c.post('/api/auth/login',json={'nim':'petugas','password':'x'});assert r.status_code==401
assert c.get('/api/alat').status_code==401
# register + login mahasiswa
assert c.post('/api/auth/register',json={'nama':'Budi','nim':'103112400099','password':'abcdef','konfirmasi':'abcdef'}).status_code==201
assert c.post('/api/auth/register',json={'nama':'Budi','nim':'103112400099','password':'abcdef','konfirmasi':'abcdef'}).status_code==409
tm=c.post('/api/auth/login',json={'nim':'103112400099','password':'abcdef'}).json['token']
# CRUD alat
assert c.post('/api/alat',json={'nama':'X','kategori':'Y','kondisi':'Baik'},headers=H(tm)).status_code==403
r=c.post('/api/alat',json={'nama':'Laptop','kategori':'Komputer','kondisi':'Baik'},headers=H(tp));assert r.status_code==201;aid=r.json['id_alat']
assert c.patch(f'/api/alat/{aid}',json={'kondisi':'Baik','nama':'Laptop Lenovo'},headers=H(tp)).json['nama']=='Laptop Lenovo'
# pinjam: A001 sedang dipinjam
r=c.post('/api/peminjaman',json={'id_alat':'A001','jatuh_tempo':DUE},headers=H(tm));assert r.status_code==409,r.json
r=c.post('/api/peminjaman',json={'id_alat':aid,'tanggal_pinjam':'2026-12-05','jatuh_tempo':'2026-12-01'},headers=H(tm));assert r.status_code==400
r=c.post('/api/peminjaman',json={'id_alat':aid,'jatuh_tempo':DUE},headers=H(tm));assert r.status_code==201;tid=r.json['id_peminjaman']
assert c.delete(f'/api/alat/{aid}',headers=H(tp)).status_code==409
assert len(c.get('/api/peminjaman',headers=H(tm)).json)==1
assert c.patch(f'/api/peminjaman/{tid}',json={'tanggal_kembali':TODAY},headers=H(tp)).json['status']=='Dikembalikan'
assert c.get('/api/dashboard',headers=H(tp)).json['total_alat']==6
assert c.delete(f'/api/peminjaman/{tid}',headers=H(tp)).status_code==200
assert c.delete(f'/api/alat/{aid}',headers=H(tp)).status_code==200
assert c.get('/api/alat/ZZZ',headers=H(tp)).status_code==404
assert c.get('/api/peminjam',headers=H(tm)).json[0]['nim']=='103112400099'
assert c.delete('/api/peminjam/P001',headers=H(tp)).status_code==409
assert c.get('/').status_code == 200
assert b'dist/app.js' in c.get('/').data
assert c.get('/style.css').status_code == 200
assert c.get('/dist/app.js').status_code == 200
assert c.get('/.env').status_code == 404
assert c.get('/node_modules/dotenv/package.json').status_code == 404
print('SEMUA TEST LULUS')
