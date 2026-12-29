from check3 import *
import threading,sys,types,uvicorn,json
from datetime import datetime,date
from decimal import Decimal
from fastapi.testclient import TestClient
db.commit()
db2=sqlite3.connect(':memory:',check_same_thread=False)
db.backup(db2)
db2.execute('pragma foreign_keys=on')
db2.create_function('YEAR',1,lambda x:int(x[:4]))
db2.create_function('MONTH',1,lambda x:int(x[5:7]))
class Bridge:
 def cursor(self):return self
 def execute(self,q,*args):
  q=q.replace('dbo.','').replace("N'%","'%").replace(' WITH (UPDLOCK,HOLDLOCK)','').strip().lstrip(';')
  q=q.replace('OUTPUT INSERTED.KontrolID VALUES (?,?,?,?)','VALUES (?,?,?,?) RETURNING KontrolID')
  self.c=db2.execute(q,tuple(x.isoformat() if isinstance(x,date) else float(x) if isinstance(x,Decimal) else x for x in args))
  self.description=self.c.description
  return self
 def fetchall(self):return [tuple(datetime.fromisoformat(x) if f[0] in ('UretimAni','KontrolAni','BitisAni','IlkUretimAni') and x is not None else x for f,x in zip(self.description,row)) for row in self.c.fetchall()]
 def fetchone(self):
  x=self.c.fetchone()
  if x and len(x)==3 and self.description[0][0]=='PartiNo':x=(x[0],datetime.fromisoformat(x[1]),x[2])
  return x
 def close(self):pass
 def commit(self):db2.commit()
 def rollback(self):db2.rollback()
sys.modules['pyodbc']=types.SimpleNamespace(connect=lambda *arg,**kw:Bridge(),Error=sqlite3.Error,IntegrityError=sqlite3.IntegrityError)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'SourceCode'))
import panel
from panel import app
stamp=datetime(2026,12,30,0,40,0)
panel.now_local=lambda:stamp
cli=TestClient(app)
cat=cli.get('/api/katalog').json()
assert len(cat)==35
for path in ['/','/panel.css','/panel.js','/kalite.js','/tanimlar.js']:
 assert cli.get(path).status_code==200
def get(name,**args):
 r=cli.get('/api/'+name,params=args)
 assert r.status_code==200, str(r.text)
 return r.json()
assert get('takvim')==dict(simdi="2026-12-30T00:40:00",ilk="2026-01-01")
queries={q['no']:get('analiz/'+q['no']) for q in cat}
print('rows',[(k,x['adet']) for k,x in queries.items()])
dash=get('panel')
assert dash['A02']==[[1200,1146,54,140,1006,12.22]]
assert len(dash['A03'])==9 and len(dash['D01'])==6 and sum(r[1] for r in dash['D02'])==165952 and sum(r[1] for r in dash['D03'])==213
assert get('panel',bas='2026-01-01',son='2026-01-31')['A02'][0][0]==200
assert get('panel',bas='2026-08-01',son='2026-08-31')['A02']==[[0,0,0,0,0,None]]
assert cli.get('/api/panel?bas=2026-03-02&son=2026-03-01').status_code==400
assert cli.get('/api/analiz/A00').status_code==404
assert get('analiz/Y01',ara='AK-0001')['adet']==1
assert get('analiz/Y01',durum=2)['adet']==54
assert get('analiz/Y01',ara='%')['adet']==0
assert get('analiz/Y02',arac='AK-0001')['adet']==3
assert queries['Y03']['adet']==120
headers={'X-AutoKalite':'panel-v3'}
data={'no':'AK-1201','parti':'P001','renk':'Gri'}
def ins(body):return cli.post('/api/araclar',headers=headers,json=body)
assert cli.post('/api/araclar',json=data).status_code==403
assert ins(data|{'renk':'  '}).status_code==422
assert ins(data|{'parti':'XXXX'}).status_code==422
assert ins(data|{'zaman':'2099-01-01T11:00'}).status_code==422
assert ins(data|{'zaman':'2018-01-01T10:00:01'}).status_code==422
assert ins(data).json()['zaman']==stamp.isoformat()
assert get('panel',bas='2026-12-30',son='2026-12-30')['A02']==[[1,0,1,0,0,None]]
assert get('analiz/A02',bas='2026-01-01',son='2026-06-30')['satirlar']==dash['A02']
stamp=datetime(2027,1,1,0,0,0)
assert get('takvim')['simdi']=='2027-01-01T00:00:00'
assert get('analiz/A02')['satirlar'][0][0]==1201
assert get('panel',bas='2027-01-01')['A02'][0][0]==0
assert ins(data).status_code==409
assert get('panel')['A02']==[[1201,1146,55,140,1006,12.22]]
assert cli.put('/api/araclar/AK-1201',headers=headers,json=data|{'renk':'Yeşil'}).status_code==200
assert get('analiz/Y01',ara='AK-1201')['satirlar'][0][5]=='Yeşil'
assert get('analiz/Y01',ara='AK-1201')['satirlar'][0][6]=='2026-12-30T00:40:00'
assert cli.put('/api/araclar/AK-1201',headers=headers,json=data|{'zaman':'2025-03-05T15:00:00'}).status_code==422
assert cli.delete('/api/araclar/AK-1201',headers=headers).status_code==200
assert cli.delete('/api/araclar/AK-0001',headers=headers).status_code==409
assert cli.put('/api/araclar/AK-0001',headers=headers,json=data|{'no':'AK-0001','parti':'P002'}).status_code==409
assert get('panel')==dash
print('backend tests passed',flush=True)
from collections import Counter
from pathlib import Path
import panel,base64,tempfile,io
from PIL import Image
qc=get("kalite")
print('phases',Counter(r[4] for r in qc['kuyruk']))
assert len(qc['kuyruk'])==96
assert len(get("kalite/AK-0001")["gecmis"])==3
assert get("kalite/AK-0003")['arac'][7] is None
assert cli.get('/api/kalite/AK-9999').status_code==404
assert len(qc["denetciler"])==6 and len(qc["bolgeler"])==6
def check(path,fields,expect=200):
 r=cli.post('/api/kalite/'+path,json=fields,headers=headers)
 assert r.status_code==expect, (r.text,expect)
 return r.json()
sample=dict(sira=1,sicil="K1",sonuc='kusurlu',bulgular=[dict(bolge='B1',tur='T1',seviye=2,adet=1)])
route='AK-0003/kontrol'
stamp=datetime(2026,1,1,5,0,0)
check(route,sample,422)
stamp=datetime(2026,12,31,23,59,57)
check(route,sample)
assert get("panel")==dash
check(route,sample|{'zaman':'2025-01-01T00:00'},422)
check(route,sample|{'zaman':'2099-01-01T00:00'},422)
check(route,sample|{'sicil':'K9'},422)
check(route,sample|{'sira':2},409)
check(route,sample|{'bulgular':[]},422)
check(route,sample|{'sonuc':'gecti'},422)
check(route,sample|{'fotograf':'fake'},422)
check(route,sample|{'bulgular':[dict(bolge='B1',tur='T1',seviye=4,adet=1)]},422)
check(route,sample|{'bulgular':[dict(bolge='XZ',tur='T1',seviye=1,adet=1)]},422)
check('AK-0002/kontrol',sample|{'sira':2},409)
db2.execute("UPDATE Personel SET Aktif=0 WHERE Sicil='K1'")
db2.commit()
check(route,sample,422)
db2.execute("UPDATE Personel SET Aktif=1 WHERE Sicil='K1'")
db2.commit()
assert get('panel')==dash
with tempfile.TemporaryDirectory() as tmp:
 panel.PHOTO_DIR=Path(tmp)/'KaliteFotograflari'
 buf=io.BytesIO()
 Image.new('RGB',(5,5),'red').save(buf,format="PNG")
 photo=base64.b64encode(buf.getvalue()).decode()
 # Üretilen 5x5 test dosyası yalnızca doğrulama için ve geçici dizinde.
 fields=sample|{'prova':False,'fotograf':photo,'bulgular':sample['bulgular']+[dict(bolge='B1',tur='T1',seviye=3,adet=2)]}
 db2.execute("CREATE TRIGGER trial BEFORE INSERT ON Fotograf BEGIN SELECT RAISE(ABORT,'fail'); END;")
 check(route,fields,409)
 assert not list(panel.PHOTO_DIR.iterdir())
 assert get('panel')==dash
 db2.execute("DROP TRIGGER trial")
 stamp=datetime(2026,12,31,23,59,59)
 assert check(route,fields)['zaman']==stamp.isoformat()
 chk=get('kalite/AK-0003')
 assert chk['bulgular'][0][3:5]==[3,3]
 pic=chk['fotograflar'][0][1]
 img=cli.get('/api/fotograf/'+str(pic));assert img.status_code==200 and img.content[:2]==bytes([255,216])
 assert get('panel')['A02'][0][0:5]==[1200,1147,53,141,1006]
 check(route,fields,409)
 again=dict(sira=2,sicil="K2",sonuc='gecti',bulgular=[],prova=False)
 check(route,again,409)
 fix=dict(bulgu_id=chk['bulgular'][0][0],islem="Boya düzeltme",tutar="125.75")
 check('AK-0003/onarim',fix)
 check('AK-0003/onarim',fix|{'tutar':-1},422)
 check('AK-0003/onarim',fix|{'zaman':'2026-01-01T07:00'},422)
 check('AK-0004/onarim',fix,409)
 stamp=datetime(2026,12,31,23,59,58)
 check('AK-0003/onarim',fix,422)
 stamp=datetime(2027,1,1,0,0,1)
 assert check('AK-0003/onarim',fix|{'prova':False})['zaman']==stamp.isoformat()
 check('AK-0003/onarim',fix,409)
 check(route,again|{'zaman':'2026-01-01T08:29'},422)
 stamp=datetime(2027,1,1,0,0,0)
 check(route,again,422)
 stamp=datetime(2027,1,1,0,0,20)
 assert check(route,again)['zaman']==stamp.isoformat()
 final=get('kalite/AK-0003')
 assert final['arac'][7]==2 and final['arac'][9]==0
 assert get('analiz/A01')['satirlar'][2][1:]==[1,0,2]
 assert get('panel')['A02'][0][0:5]==[1200,1147,53,141,1006]
 assert db2.execute('pragma foreign_key_check').fetchall()==[]
 print('Control, validation, repair, photo, atomic rollback, reinspection and KPI tests passed.')

assert final['gecmis'][0][1]=='2026-12-31T23:59:59'
assert final['gecmis'][0][-1]=='2027-01-01T00:00:01'
assert final['gecmis'][1][1]=='2027-01-01T00:00:20'
assert get('panel')['A02'][0][0]==1200
assert get('analiz/A02')['satirlar']==get('panel')['A02']
stamp=datetime(2027,2,12,9,11,22)
assert ins(data).status_code==201
assert get('panel')['A02'][0][0]==1201
assert get('panel',bas='2027-02-12',son='2027-02-12')['A02'][0][:3]==[1,0,1]
assert get('panel',bas='2026-01-01',son='2026-12-31')['A02'][0][0]==1200
assert get('analiz/Y01',ara='AK-1201')['satirlar'][0][6]=='2027-02-12T09:11:22'
print('Clock tests passed: all 35 queries, car creation & edit, repair & recheck, year rollover, custom dates')
# Replay the student's example against a private, temporary test database via the API.
stamp=datetime(2026,12,30,0,53,35)
testcar=dict(no='DENE-3002',parti='P004',renk='Siyah')
assert ins(testcar).status_code==201
stamp=datetime(2026,12,30,0,58,58)
check('DENE-3002/kontrol',dict(sira=1,sicil='K1',sonuc='kusurlu',bulgular=[dict(bolge='B4',tur='T1',seviye=2,adet=1)],prova=False))
finding=get('kalite/DENE-3002')['bulgular'][0][0]
stamp=datetime(2026,12,30,1,0,20)
check('DENE-3002/onarim',dict(bulgu_id=finding,islem='Lokal boya rötuşu ve yüzey polisajı',tutar='750.00',prova=False))
stamp=datetime(2026,12,30,1,1,49)
check('DENE-3002/kontrol',again)
expected=['DENE-3002',1,'Sağ ön kapı','Boya çiziği','Lokal boya rötuşu ve yüzey polisajı',750,'2026-12-30T01:00:20']
def query(a='700',b='800',car='dene-3002'):
 return get('analiz/A15',arac=car,en_az=a,en_cok=b)
assert query()['satirlar']==[expected]
assert query('750,00','750.00',' DENE-3002 ')['satirlar']==[expected]
assert query('750,01','800')['adet']==query('700','749,99')['adet']==0
assert query(0,'9999999999.99','DENE-0000')['adet']==0
assert query(0,0)['adet']==0
assert get('analiz/A15')==query(car='')
assert query(0,9999999,'')['adet']==db2.execute('select count(*) from Onarim').fetchone()[0]
assert get('analiz/Y02',arac='DENE-3002')['adet']==2
assert cli.get('/api/analiz/Y02?arac=').status_code==422
for a,b in [(800,700),('-1',10),('1.000',10),('',700),('NaN',900),('1e5',900),(750,'750,123'),(1,'10000000000.00')]:
 r=cli.get('/api/analiz/A15',params={'en_az':a,'en_cok':b})
 assert r.status_code==422 and 'detail' in r.json(),(a,b,r.status_code)
assert cat[14]['no']=='A15' and 'BETWEEN' in cat[14]['sql'] and cat[15]['no']=='D01'
assert cat[19]['no']=='Y02' and cat[19]['ad']=='Araç geçmişi'
assert not db2.execute('pragma foreign_key_check').fetchall()
print('A15 verified, blank and specific vehicle, two inspections, one repair, decimal handling, bounds, invalid amounts, catalog, Y02 and FK checks.')
def change_def(k,method,data,status):
 url='/api/tanimlar/'+k+('' if method=='POST' else '/'+data['kod'])
 r=cli.request(method,url,headers=headers,json=data if method!='DELETE' else None)
 assert r.status_code==status,(r.text,k,method)
for key in ['T01','T02','T03','T04','T05','T06']:
 item={'kod':'ZT-01','ad':'Örnek tanım'} if key!='T06' else {'kod':'ZT-01','model':'M1','hat':'H1','vardiya':'V1'}
 if key=='T06':
  for col,k in zip(['model','hat','vardiya'],['T01','T02','T03']):
   item[col]=get('analiz/'+k)['satirlar'][0][0]
 change_def(key,'POST',item,201)
 change_def(key,'POST',item,409)
 if key!='T06':item.update(ad='Örnek düzeltme',aktif=False)
 else:item['hat']=get('analiz/T02')['satirlar'][1][0]
 change_def(key,'PUT',item,200)
 r=next(row for row in get('analiz/'+key)['satirlar'] if row[0]=='ZT-01')
 assert (r[2]==item['hat']) if key=='T06' else (r[1]==item['ad'])
 if key=='T04': assert r[2]==0
 change_def(key,'DELETE',item,200)
 change_def(key,'DELETE',item,404)
 used=next(row for row in get('analiz/'+key)['satirlar'] if row[-1])
 change_def(key,'DELETE',{'kod':used[0]},409)
 if key=='T06':change_def(key,'PUT',dict(item,kod=used[0]),409)
change_def('T01','POST',{'kod':'TEST','ad':' '},422)
change_def('T07','POST',{'kod':'TEST','ad':'y'},404)
assert not db2.execute('PRAGMA foreign_key_check').fetchall()
print('6 yönetim listesi, ekleme, güncelleme, silme, zorunlu alan ve ilişki denetimleri geçti.')
