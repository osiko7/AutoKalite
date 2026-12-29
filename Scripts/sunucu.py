"""Yerel Windows kurulumu ve özel teslim yedeği. GitHub'a veri göndermez."""
from contextlib import closing
from datetime import datetime
import hashlib
import os
from pathlib import Path
import re
import shutil
import sys
import uuid
import zipfile
import pyodbc

ROOT = Path(__file__).resolve().parents[1]
SERVER = os.getenv('AUTOKALITE_SERVER', r'.\SQLEXPRESS')

def connect():
    return pyodbc.connect(
        'DRIVER={ODBC Driver 18 for SQL Server};SERVER='+SERVER+
        ';DATABASE=master;Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;',
        autocommit=True,timeout=10)

def execute(cur, query, *args):
    cur.execute(query,*args)
    while cur.nextset():
        pass

def check(cur):
    if cur.execute("SELECT DB_ID(N'AutoKalite')").fetchone()[0] is None:
        raise RuntimeError("Veritabanı yok. Kur.cmd ile kurulumu başlatın.")
    execute(cur,'USE [AutoKalite]')
    names={x[0] for x in cur.execute("SELECT name FROM sys.objects WHERE schema_id=SCHEMA_ID('dbo') AND type IN ('U','V')")}
    needed=set("Arac Kontrol Bulgu Onarim Fotograf UretimPartisi Model Hat Vardiya Bolge HataTuru Personel vw_KontrolSonuc vw_IlkKontrol vw_SonKontrol".split())
    if needed-names:
        raise RuntimeError("Mevcut şema eksik. Hiçbir tablo silinmedi. Eksikler "+', '.join(sorted(needed-names)))
    print('Bağlantı hazır. Araç sayısı',cur.execute('SELECT COUNT(*) FROM dbo.Arac').fetchone()[0])

def install(cur):
    if cur.execute("SELECT DB_ID(N'AutoKalite')").fetchone()[0] is not None:
        print("Mevcut AutoKalite veritabanı korunuyor. Veri yükleme atlandı.")
    else:
        setup=(ROOT/'TumKodlar.sql').read_text(encoding='utf-8-sig').split('-- OKUMA BÖLÜMÜ')[0]
        for block in re.split(r'(?im)^GO[ \t]*$',setup):
            if block.strip():
                execute(cur,block)
    check(cur)

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').digest()

def archive(backup, stamp):
    # Sadece dağıtım listesinde bulunan proje dosyaları ve doğrulanmış yedek.
    paths=(ROOT/'Scripts/paket.txt').read_text(encoding='utf-8').splitlines()
    target=ROOT/('AutoKalite_Teslim_'+stamp+'.zip')
    with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as zipf:
        for name in paths:
            rel=Path(name)
            if rel.is_absolute() or '..' in rel.parts or not name:
                raise ValueError("Geçersiz paket yolu")
            zipf.write(ROOT/rel, 'AutoKalite/'+rel.as_posix())
        zipf.write(backup,'AutoKalite/Database.bak')
    with zipfile.ZipFile(target) as z:
        if z.testzip() is not None:
            raise RuntimeError("ZIP doğrulaması başarısız.")
    print('Yedekli teslim dosyası hazır. Yalnızca ders teslim kanalında paylaşın.\n',target)

def backup(cur):
    check(cur)
    folder=cur.execute("SELECT CONVERT(nvarchar(4000), SERVERPROPERTY('InstanceDefaultBackupPath'))").fetchone()[0]
    if not folder:
        raise RuntimeError("Yedek dizini alınamadı. SSMS üzerinden tam yedek alın.")
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:6]
    remote=Path(folder)/('AutoKalite_'+stamp+'.bak')
    print('SQL Server yedek yolu',remote)
    execute(cur,"DECLARE @p nvarchar(4000)=?; BACKUP DATABASE [AutoKalite] TO DISK=@p WITH COPY_ONLY,CHECKSUM,STOP_ON_ERROR;",str(remote))
    execute(cur,"DECLARE @p nvarchar(4000)=?; RESTORE VERIFYONLY FROM DISK=@p WITH CHECKSUM;",str(remote))
    print("SQL Server, yedek doğrulamasını tamamladı.")
    out=ROOT/'Database.bak'
    if out.exists():
        out=ROOT/remote.name
    try:
        with remote.open('rb') as src, out.open('xb') as dst:
            shutil.copyfileobj(src,dst)
    except OSError as exc:
        print("Dosya kopyalanamadı. Yukarıdaki doğrulanmış yedeği Windows üzerinden kopyalayın.")
        raise exc
    if digest(out)!=digest(remote):
        raise RuntimeError("Kopyanın sağlaması farklı. Sunucudaki yedek korunuyor.")
    print('Yerel yedek',out)
    archive(out,stamp)

if __name__=='__main__':
    try:
        action={'kur':install,'yedek':backup,'kontrol':check}[sys.argv[1]]
        with closing(connect()) as db:
            action(db.cursor())
    except Exception as exc:
        print('İşlem tamamlanamadı.',exc)
        sys.exit(1)
