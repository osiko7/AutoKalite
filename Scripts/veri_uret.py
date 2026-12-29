"""Sentetik eğitim verisi. Python 3.10+ ve standart kütüphane yeterlidir.
Veritabanına bağlanmaz. Üst dizinde 02_Veri.sql dosyasını yeniden yazar.
"""
from datetime import datetime, timedelta
from pathlib import Path
from random import Random

r = Random(411)
rows = {
    'Model': [('M1','Ada Sedan'),('M2','Kuzey SUV'),('M3','Yel Hatchback')],
    'Hat': [('H1','Boya A'),('H2','Boya B'),('H3','Boya C')],
    'Vardiya': [('V1','Sabah'),('V2','Akşam'),('V3','Gece')],
    'Personel': [(f'K{i}', f'Denetçi {i}',1) for i in range(1,7)],
    'Bolge': [('B1','Sol ön kapı'),('B2','Kaput'),('B3','Tavan'),('B4','Sağ ön kapı'),
              ('B5','Bagaj kapağı'),('B6','Sol arka çamurluk')],
    'HataTuru': [('T1','Boya çiziği'),('T2','Göçük'),('T3','Boya akması'),
                 ('T4','Renk farkı'),('T5','Toz izi'),('T6','Boya kabarcığı')],
    'UretimPartisi': [], 'Arac': [], 'Kontrol': [], 'Bulgu': [], 'Onarim': []
}
def add_control(car, seq, tm, flaws, repair):
    cid = len(rows['Kontrol'])+1
    rows['Kontrol'].append((cid,car,seq,tm,r.choice(rows['Personel'])[0]))
    for kind,zone,level,count in flaws:
        bid = len(rows['Bulgu'])+1
        rows['Bulgu'].append((bid,cid,kind,zone,level,count))
        if repair:
            action = {'T1':'Yüzey rötuşu','T2':'Göçük düzeltme','T3':'Boya düzeltme',
                      'T4':'Yeniden boyama','T5':'Yüzey temizliği','T6':'Yeniden boyama'}[kind]
            rows['Onarim'].append((bid,tm+timedelta(minutes=100),action,level*count*r.randint(200,650)))

# Altı ay boyunca seçili 120 üretim partisinden onar araçlık örneklem.
# Vardiya başlangıçları 06, 14 ve 22. Oranlar tamamen kurgusaldır.
for p in range(120):
    month = p//20+1
    shift = r.randrange(3)
    line = r.randrange(3)
    part = f'P{p+1:03}'
    rows['UretimPartisi'].append((part,r.choice(rows['Model'])[0],f'H{line+1}',f'V{shift+1}'))
    start = datetime(2026,month,p%20+1,6+shift*8)
    for j in range(10):
        n=p*10+j+1
        car=f'AK-{n:04}'
        made=start+timedelta(minutes=8*j)
        rows['Arac'].append((car,part,made,r.choice(['Beyaz','Gri','Mavi','Siyah','Kırmızı'])))
        if n==3 or (n>4 and r.random()<0.045):
            continue
        tm=made+timedelta(minutes=20)
        flaws=[]
        if n==1:
            flaws=[('T1','B1',1,1),('T2','B2',2,1)]
        elif n==4:
            flaws=[('T2','B3',2,1)]
        elif n>4 and r.random()<0.08+0.04*(line==1)+0.05*(shift==2)+0.02*(month==4):
            for zone in r.sample(rows['Bolge'],1+int(r.random()<0.24)):
                flaws.append((r.choice(rows['HataTuru'])[0],zone[0],r.randint(1,3),r.choice([1,1,1,2])))
        repair=n==1 or (n>4 and bool(flaws) and r.random()<0.80)
        add_control(car,1,tm,flaws,repair)
        if repair and (n==1 or r.random()<0.88):
            remaining=[] if n==1 or r.random()<0.90 else flaws[:1]
            add_control(car,2,tm+timedelta(hours=3),remaining,False)

# Basit veri doğrulama. Dışarıdan ve kullanıcıdan veri alırken parametreli SQL kullan.
for table,data in rows.items():
    assert len({x[0] for x in data})==len(data), table
    assert all(all(v is not None and str(v).strip() for v in x) for x in data)
cars={a[0]:a[2] for a in rows['Arac']}
controls={c[0]:c for c in rows['Kontrol']}
assert len({(c[1],c[2]) for c in controls.values()})==len(controls)
assert all(c[3]>=cars[c[1]] for c in controls.values())
assert len({b[1:4] for b in rows['Bulgu']})==len(rows['Bulgu'])
assert all(1<=b[4]<=3 and b[5]>0 for b in rows['Bulgu'])
assert all(x[3]>=0 and x[1]>=controls[rows['Bulgu'][x[0]-1][1]][3] for x in rows['Onarim'])

def literal(v):
    if isinstance(v,int): return str(v)
    if isinstance(v,datetime): return "'"+v.isoformat()+"'"
    return "N'"+v.replace("'","''")+"'"

cols=['ModelKodu,ModelAdi','HatKodu,HatAdi','VardiyaKodu,VardiyaAdi','Sicil,Rumuz,Aktif',
      'BolgeKodu,BolgeAdi','TurKodu,TurAdi','PartiNo,ModelKodu,HatKodu,VardiyaKodu',
      'AracNo,PartiNo,UretimAni,Renk','KontrolID,AracNo,Sira,KontrolAni,Sicil',
      'BulguID,KontrolID,TurKodu,BolgeKodu,Seviye,Adet','BulguID,BitisAni,Islem,MaliyetTL']
sql=["""-- AUTOKALİTE | Sentetik örneklem | Yalnızca yeni kurulan boş şemada bir kez çalıştır.
SET NOCOUNT ON;
SET XACT_ABORT ON;
IF DB_NAME() <> N'AutoKalite' THROW 51000, N'AutoKalite veritabanını seçin.', 1;
IF @@TRANCOUNT <> 0 THROW 51001, N'Yeni sorgu penceresi açın.', 1;
BEGIN TRY
    BEGIN TRANSACTION;"""]
for k,(table,data) in enumerate(rows.items()):
    sql.append(f"IF EXISTS (SELECT 1 FROM dbo.{table}) THROW 51002, N'{table} boş olmalı.', 1;")
    if table in ['Kontrol','Bulgu']: sql.append(f'SET IDENTITY_INSERT dbo.{table} ON;')
    for i in range(0,len(data),500):
        sql.append(f'-- V{k+1:02}.{i//500+1} | {table} için örnek satırları üst kayıtlardan sonra ekle.')
        sql.append(f'INSERT INTO dbo.{table} ({cols[k]}) VALUES')
        sql.append(',\n'.join('('+','.join(map(literal,row))+')' for row in data[i:i+500])+';')
    if table in ['Kontrol','Bulgu']: sql.append(f'SET IDENTITY_INSERT dbo.{table} OFF;')
    print(table,len(data))
sql.append("""COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;
-- V12. Araç ve ilk kontrol sayılarını ayrı ayrı doğrula.
SELECT COUNT(*) AS AracSayisi, COUNT(i.KontrolID) AS IlkKontrolSayisi,
       SUM(i.Kusurlu) AS IlkKusurluSayisi FROM dbo.Arac a LEFT JOIN dbo.vw_IlkKontrol i ON a.AracNo=i.AracNo;""")
(Path(__file__).resolve().parents[1]/'02_Veri.sql').write_text('\n'.join(sql)+'\n',encoding='utf-8-sig')
