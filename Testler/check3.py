from pathlib import Path
import re,sqlite3
def read(i):return next(Path(__file__).resolve().parents[1].glob('0'+str(i)+'*.sql')).read_text(encoding='utf-8-sig').replace('dbo.','')
db=sqlite3.connect(':memory:')
db.execute('pragma foreign_keys=on')
schema=read(1)
db.executescript(schema[schema.index('CREATE TABLE'):schema.index('-- S05')].replace('int IDENTITY(1,1) PRIMARY KEY','INTEGER PRIMARY KEY'))
for v in re.findall("EXEC\\(N'(.*?)'\\);",schema,re.S):
 db.executescript(v)
load=read(2)
db.executescript(re.sub("N'","'",'\n'.join(re.findall("INSERT INTO .*?;",load,re.S))))
assert not db.execute('pragma foreign_key_check').fetchall()
db.create_function('YEAR',1,lambda x:int(x[:4]))
db.create_function('MONTH',1,lambda x:int(x[5:7]))
q=read(3).replace("@Baslangic","'2026-01-01'").replace("@BitisHaric","'2026-07-01'").replace("N'%kapı%'","'%kapı%'")
for i,item in enumerate(re.split('-- A[0-9]{2}.*?\n',q)[1:],1):
 r=db.execute(item.strip().lstrip(';')).fetchall()
 print(i,len(r),r[:4] if i==1 else r[:1])
print('views',db.execute("select count(*) from sqlite_master where type='view'").fetchone())
print(db.execute('select count(*) from vw_SonKontrol where Kusurlu=1').fetchone())
print(db.execute('select sum(MaliyetTL) from Onarim').fetchone())
print(db.execute('select sum(Adet) from Bulgu b join vw_IlkKontrol i on i.KontrolID=b.KontrolID').fetchone())
print(db.execute('select count(*) from vw_IlkKontrol i join Arac a on i.AracNo=a.AracNo where a.AracNo like "AK-000_" and a.AracNo<="AK-0004"').fetchone())
