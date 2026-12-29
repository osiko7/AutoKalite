"""AutoKalite | SQL Server kalite kontrol paneli."""
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from decimal import Decimal
import logging
import os
from pathlib import Path
import re

import pyodbc
from fastapi import FastAPI, HTTPException, Request, Depends, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator
from starlette.middleware.trustedhost import TrustedHostMiddleware

HERE = Path(__file__).resolve().parent
SERVER = os.getenv("AUTOKALITE_SERVER", r".\SQLEXPRESS")
DB = ("DRIVER={ODBC Driver 18 for SQL Server};SERVER=" + SERVER +
      ";DATABASE=AutoKalite;Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;")
app = FastAPI(title="AutoKalite")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost","127.0.0.1","testserver"])

# Bilinen dosyalar dışında dosya yolu veya serbest sorgu kabul edilmez.
@app.get("/")
def home():
    return FileResponse(HERE/"index.html", headers={"Cache-Control":"no-store"})

@app.get("/panel.css")
def css():
    return FileResponse(HERE/"panel.css", media_type="text/css", headers={"Cache-Control":"no-cache"})

@app.get("/panel.js")
def js():
    return FileResponse(HERE/"panel.js", media_type="text/javascript", headers={"Cache-Control":"no-cache"})

@app.exception_handler(RequestValidationError)
async def form_error(request, exc):
    if any(e.get("loc",())[-1:]==("zaman",) for e in exc.errors()):
        return JSONResponse(status_code=422,content={"detail":"Saat otomatik kaydedilir. Sayfayı Ctrl+F5 ile yenileyin."})
    return JSONResponse(status_code=422, content={"detail":"Zorunlu alanları, tarih biçimini ve karakter sınırlarını kontrol edin."})

@contextmanager
def database():
    """Okuma ve yazmada her istek kendi bağlantısını kullanır."""
    try:
        conn = pyodbc.connect(DB, timeout=6, autocommit=False)
        try:
            yield conn.cursor()
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    except pyodbc.IntegrityError as exc:
        raise HTTPException(409, "Kayıt zaten var veya bir ilişki kuralı ihlal edildi. Bilgileri yenileyip kontrol edin.") from exc
    except pyodbc.Error as exc:
        logging.exception("Veritabanı işlemi başarısız")
        raise HTTPException(503, "SQL işlemi tamamlanamadı. Sunucu adını, AutoKalite bağlantısını ve terminaldeki hata kaydını kontrol edin.") from exc

# Her satırın sıra numarası yukarıdaki SQL dosyalarındaki blok numarasıyla eşleşir.
TITLES = [
 ("İlk ve son karar","LEFT JOIN, IN"),("Kalite göstergeleri","LEFT JOIN, SUM, CASE WHEN, NULLIF"),
 ("Hat ve vardiya karşılaştırması","JOIN, HAVING, GROUP BY"),("Kontrol bekleyenler","NOT EXISTS, ilişkili alt sorgu"),
 ("Çok kusurlu araçlar","COUNT DISTINCT, HAVING"),("Model başına ilk üç kusur","CTE, ROW_NUMBER, BETWEEN"),
 ("Aylık oran değişimi","CTE, LAG"),("Onarım maliyetleri","SUM, AVG, MIN, MAX"),
 ("Ortalamanın üzerindeki onarımlar","İlişkili alt sorgu, AVG"),("Tekrar kontrol başarısı","CASE WHEN, NULLIF"),
 ("Birlikte görülen kusurlar","SELF JOIN, COUNT DISTINCT"),("Ortalamayı aşan hatlar","HAVING, alt sorgu"),
 ("Onarımsız bulgular","DISTINCT, EXISTS, NOT EXISTS"),("Kapı kusurları","LIKE, IN, GROUP BY"),
 ("Onarım maliyeti aralığı","BETWEEN, INNER JOIN, ORDER BY"),
 ("Aylık kusur oranı","JOIN, GROUP BY, NULLIF"),("Türe göre harcama","JOIN, SUM, GROUP BY"),
 ("Bölgesel kusur sayıları","SUM, COUNT DISTINCT, JOIN"),("Araç arama","LIKE, COALESCE, LEFT JOIN"),
 ("Araç geçmişi","INNER JOIN, LEFT JOIN, ORDER BY"),("Üretim partileri","INNER JOIN, ORDER BY")]
TITLES += [
 ("İşlem bekleyen araçlar","LEFT JOIN, CASE WHEN, EXISTS"),
 ("Son kontrol kararı","INNER JOIN, LEFT JOIN"),
 ("Son bulgular ve onarımlar","INNER JOIN, LEFT JOIN, ORDER BY"),
 ("Kontrol fotoğrafları","JOIN, WHERE, ORDER BY"),
 ("Aktif denetçiler","WHERE, ORDER BY"),
 ("Kontrol bölgeleri","ORDER BY"),
 ("Kusur türleri","ORDER BY"),
 ("İlk üretim tarihi","MIN")]
TITLES += [(title,"İlişkili alt sorgu, COUNT, ORDER BY") for title in
           ("Modele göre parti sayısı","Hatlara göre partiler","Vardiyalara göre partiler",
            "Denetçi iş yükü","Türlere göre bulgular","Parti başına araç sayısı")]
CAT = {}
for file in [HERE.parent/"03_Analiz.sql", HERE/"05_Panel.sql", HERE/"06_Kalite.sql", HERE/"07_Tanimlar.sql"]:
    if not file.is_file():
        raise RuntimeError(f"{file.name} bulunamadı. SourceCode klasörü 03_Analiz.sql ile aynı dizinde olmalı.")
    content = file.read_text(encoding="utf-8-sig")
    for key,purpose,sql in re.findall(r"^-- ([ADYKT]\d{2})\. (.+?)\n(.*?)(?=^-- [ADYKT]\d{2}\.|\Z)",content,re.M|re.S):
        name,tech=TITLES[len(CAT)]
        CAT[key]=dict(no=key,ad=name,amac=purpose,teknik=tech,sql=sql.strip(),tarihli="@Baslangic" in sql)
if list(CAT)!=[f"{k}{i:02}" for k,n in (("A",15),("D",3),("Y",3),("K",8),("T",6)) for i in range(1,n+1)]:
    raise RuntimeError("03_Analiz.sql, 05_Panel.sql, 06_Kalite.sql ve 07_Tanimlar.sql başlıklarını kontrol edin.")

def now_local():
    """Yerel Windows sunucusunun saati. SQL Server datetime2(0) için tam saniye."""
    return datetime.now().replace(microsecond=0)

def earliest(cur,today):
    first=result(cur,"K08",{})["satirlar"][0][0]
    if not first:
        return today
    return min(first.date(),today)

@app.get("/api/takvim")
def calendar():
    with database() as cur:
        now=now_local()
        return {"simdi":now,"ilk":earliest(cur,now.date())}

def inputs(bas:date|None=None,son:date|None=None,
           ara:str=Query(default="",max_length=40),durum:int=Query(default=-1,ge=-1,le=2),
           arac:str|None=Query(default=None,max_length=20)):
    son=son or now_local().date()
    if (bas and bas>son) or son==date.max:
        raise HTTPException(400,"Başlangıç tarihi bitişten sonra olamaz. Geçerli bir tarih aralığı girin.")
    term=ara.strip()
    for ch in ("!", "%", "_", "["):
        term=term.replace(ch,"!"+ch)
    car=arac.strip().upper() if arac is not None else None
    return {"Baslangic":bas, "BitisHaric":son+timedelta(days=1), "Ara":"%"+term+"%",
            "Durum":durum, "AracNo":car if car is not None else "AK-0001",
            "MaliyetAraci":car or ""}

def result(cur, key, values):
    if key not in CAT:
        raise HTTPException(404,"Böyle bir analiz tanımlanmadı.")
    sql=CAT[key]["sql"]
    # Kullanıcı değerlerini SQL metnine eklemek yerine ODBC parametreleri olarak bağla.
    if CAT[key]["tarihli"] and values.get("Baslangic") is None:
        values["Baslangic"]=earliest(cur,values["BitisHaric"]-timedelta(days=1))
    args=[values[p] for p in re.findall(r"@(\w+)",sql)]
    cur.execute(re.sub(r"@\w+","?",sql),*args)
    columns=[c[0] for c in cur.description]
    rows=[list(r) for r in cur.fetchall()]
    return {"sutunlar":columns,"satirlar":rows,"adet":len(rows)}

@app.get("/api/katalog")
def catalog():
    return list(CAT.values())

def tl_amount(raw:str):
    """SQL decimal(12,2) için TL tutarı. Kuruşlar yuvarlanmadan doğrulanır."""
    normalized=raw.strip().replace(",",".")
    if not re.fullmatch(r"[0-9]{1,10}(?:[.][0-9]{1,2})?",normalized):
        raise HTTPException(422,"Tutarı 0 ile 9999999999,99 arasında, binlik ayırıcı olmadan ve en fazla iki ondalık basamakla girin.")
    return Decimal(normalized)

@app.get("/api/analiz/{no}")
def read(no:str, values:dict=Depends(inputs), en_az:str="700", en_cok:str="800"):
    if no=="A15":
        low,high=tl_amount(en_az),tl_amount(en_cok)
        if low>high:
            raise HTTPException(422,"En düşük maliyet, en yüksek maliyeti aşamaz.")
        values.update(EnAzTL=low,EnCokTL=high)
    elif no in ("Y02","K02","K03","K04") and not values["AracNo"]:
        raise HTTPException(422,"Araç numarasını girin.")
    with database() as cur:
        return result(cur,no,values)

@app.get("/api/panel")
def dashboard(values:dict=Depends(inputs)):
    with database() as cur:
        return {k:result(cur,k,values)["satirlar"] for k in ("A02","A03","D01","D02","D03")}

# Araç numarası oluşturulduktan sonra sabit kalır.
class Arac(BaseModel):
    model_config=ConfigDict(str_strip_whitespace=True, extra="forbid")
    no:str=Field(min_length=1,max_length=20,pattern=r"^[A-Za-z0-9][A-Za-z0-9-]*$")
    parti:str=Field(min_length=1,max_length=20)
    renk:str=Field(min_length=1,max_length=30)
    @field_validator("renk")
    @classmethod
    def renk_boyutu(cls, value):
        if len(value.encode("utf-16-le"))>60:
            raise ValueError("Renk çok uzun.")
        return value

def local_change(request: Request):
    # Değişiklikler yerel panelden özel bir başlıkla gelir. CORS açılmamıştır.
    if (request.headers.get("X-AutoKalite")!="panel-v3" or
        request.headers.get("sec-fetch-site","same-origin") not in ("same-origin","none")):
        raise HTTPException(403,"Bu işlemi yerel araç ekranından başlatın.")

def existing(cur, no):
    cur.execute("""SELECT a.PartiNo,a.UretimAni,
        CASE WHEN EXISTS (SELECT 1 FROM dbo.Kontrol k WHERE k.AracNo=a.AracNo)
        THEN 1 ELSE 0 END
        FROM dbo.Arac a WITH (UPDLOCK,HOLDLOCK) WHERE a.AracNo=?""",no)
    row=cur.fetchone()
    if not row:
        raise HTTPException(404,"Araç bulunamadı. Listeyi yenileyin.")
    return row

def valid_batch(cur,parti):
    cur.execute("SELECT PartiNo FROM dbo.UretimPartisi WHERE PartiNo=?",parti)
    if not cur.fetchone():
        raise HTTPException(422,"Geçerli bir üretim partisi seçin.")

@app.post("/api/araclar",status_code=201,dependencies=[Depends(local_change)])
def insert(data:Arac):
    no=data.no.upper()
    with database() as cur:
        valid_batch(cur,data.parti)
        stamp=now_local()
        # I06. Tek bir kontrol bekleyen araç ekle, tabloda otomatik denetim oluşturma.
        cur.execute("INSERT INTO dbo.Arac(AracNo,PartiNo,UretimAni,Renk) VALUES (?,?,?,?)",
                    no,data.parti,stamp,data.renk)
    return {"mesaj":f"{no} eklendi. İlk kontrolü bekliyor.","zaman":stamp}

@app.put("/api/araclar/{no}",dependencies=[Depends(local_change)])
def update(no:str,data:Arac):
    if no.upper()!=data.no.upper():
        raise HTTPException(400,"Araç numarası değiştirilemez.")
    with database() as cur:
        parti,_,checked=existing(cur,no)
        if checked and parti!=data.parti:
            raise HTTPException(409,"Kontrol geçmişi bulunan araçta yalnızca renk değiştirilebilir.")
        valid_batch(cur,data.parti)
        # U06. Değişikliği birincil anahtarla tek araca sınırla.
        cur.execute("UPDATE dbo.Arac SET PartiNo=?,Renk=? WHERE AracNo=?",
                    data.parti,data.renk,no)
    return {"mesaj":f"{no} güncellendi."}

@app.delete("/api/araclar/{no}",dependencies=[Depends(local_change)])
def delete(no:str):
    with database() as cur:
        if existing(cur,no)[2]:
            raise HTTPException(409,"Kontrol geçmişi bulunan araçlar silinemez.")
        # D06. Araç ve kontrol arasındaki FK da silmeye karşı son korumayı sağlar.
        cur.execute("DELETE FROM dbo.Arac WHERE AracNo=?",no)
    return {"mesaj":f"{no} silindi."}

# 3. sürüm. Fotoğraf yüklemesi isteğe bağlıdır. Diğer işlevler Pillow gerektirmez.
import base64
import binascii
import io
import uuid
from typing import Literal
try:
    from PIL import Image, ImageOps
except ImportError:
    Image = None

PHOTO_DIR = HERE.parent / "KaliteFotograflari"
LIMIT = 4*1024*1024

@app.get("/kalite.js")
def quality_script():
    return FileResponse(HERE / "kalite.js", media_type="text/javascript", headers={"Cache-Control":"no-cache"})

def safe_photo(value):
    if not value:
        return None
    if not Image:
        raise HTTPException(422,"Fotoğraf için önce Pillow kurup paneli yeniden başlatın.")
    try:
        raw=base64.b64decode(value,validate=True)
        if not raw or len(raw)>LIMIT:
            raise ValueError("Dosya boyutu")
        with Image.open(io.BytesIO(raw),formats=["JPEG","PNG"]) as photo:
            if photo.width*photo.height>20_000_000:
                raise ValueError("Çözünürlük")
            photo.load()
            photo=ImageOps.exif_transpose(photo).convert("RGB")
            photo.thumbnail((1920,1920))
            out=io.BytesIO()
            photo.save(out,format="JPEG",quality=88)
            return out.getvalue()
    except (ValueError,binascii.Error,OSError,Image.DecompressionBombError,SyntaxError) as exc:
        raise HTTPException(422,"Geçerli bir JPEG veya PNG seçin. Sınır 4 MB ve 20 megapikseldir.") from exc

@app.get("/api/fotograf/{photo_id}")
def serve_photo(photo_id:int):
    with database() as cur:
        cur.execute("SELECT DosyaYolu FROM dbo.Fotograf WHERE FotografID=?",photo_id)
        row=cur.fetchone()
    if not row or not re.fullmatch(r"KaliteFotograflari/[0-9a-f]{32}\.jpg",row[0]):
        raise HTTPException(404,"Fotoğraf bulunamadı.")
    path=PHOTO_DIR / row[0].split("/")[1]
    if not path.is_file() or path.is_symlink():
        raise HTTPException(404,"Görsel dosyası yerinde bulunamadı.")
    return FileResponse(path,media_type="image/jpeg",headers={"X-Content-Type-Options":"nosniff"})

def rows(cur,key,no=""):
    return result(cur,key,{"AracNo":no})["satirlar"]

@app.get("/api/kalite")
def queue():
    with database() as cur:
        return dict(kuyruk=rows(cur,"K01"),denetciler=rows(cur,"K05"),
                    bolgeler=rows(cur,"K06"),turler=rows(cur,"K07"),fotograf=Image is not None)

@app.get("/api/kalite/{no}")
def dossier(no:str):
    with database() as cur:
        car=rows(cur,"K02",no.upper().strip())
        if not car:
            raise HTTPException(404,"Araç bulunamadı. Araç numarasını kontrol edin.")
        code=car[0][0]
        return dict(arac=car[0],bulgular=rows(cur,"K03",code),
                    gecmis=rows(cur,"Y02",code),fotograflar=rows(cur,"K04",code))

class Form(BaseModel):
    model_config=ConfigDict(str_strip_whitespace=True,extra="forbid")

class Bulgu(Form):
    bolge:str=Field(min_length=1,max_length=10)
    tur:str=Field(min_length=1,max_length=10)
    seviye:int=Field(ge=1,le=3,strict=True)
    adet:int=Field(ge=1,le=32767,strict=True)

class KontrolForm(Form):
    sira:int=Field(ge=1,le=32767,strict=True)
    sicil:str=Field(min_length=1,max_length=10)
    sonuc:Literal["gecti","kusurlu"]
    bulgular:list[Bulgu]=Field(max_length=60)
    fotograf:str|None=Field(default=None,max_length=5600000)
    aciklama:str=Field(default="",max_length=160)
    prova:bool=Field(default=True,strict=True)

class OnarimForm(Form):
    bulgu_id:int=Field(ge=1,strict=True)
    islem:str=Field(min_length=2,max_length=120)
    tutar:Decimal=Field(ge=0,max_digits=12,decimal_places=2)
    prova:bool=Field(default=True,strict=True)

def check_size(text,limit):
    if len(text.encode('utf-16-le'))>2*limit:
        raise HTTPException(422,"Girdiğiniz açıklamayı kısaltın.")

def current(cur,no):
    # Aynı araca gelen kayıtları sırala. Durum kilit alındıktan sonra tekrar okunur.
    existing(cur,no)
    car=rows(cur,"K02",no)[0]
    findings=rows(cur,"K03",no)
    return car,findings

@app.post("/api/kalite/{no}/kontrol", dependencies=[Depends(local_change)])
def inspect_car(no:str, data:KontrolForm):
    no=no.strip().upper()
    if (data.sonuc=="kusurlu") != bool(data.bulgular):
        raise HTTPException(422,"Kusurlu araçta en az bir bulgu olmalı. Geçen araçta bulgu bulunamaz.")
    check_size(data.aciklama,160)
    if data.aciklama and not data.fotograf:
        raise HTTPException(422,"Açıklama girmek için önce fotoğraf seçin.")
    jpeg=safe_photo(data.fotograf)
    created=None
    try:
        with database() as cur:
            car,prior=current(cur,no)
            if data.sira!=(car[7] or 0)+1:
                raise HTTPException(409,"Kontrol sırası değişti. Aracı tekrar açın.")
            if car[9]==0:
                raise HTTPException(409,"Aracın son kontrolü başarılı. Bu kontrol süreci tamamlandı.")
            if any(r[6] is None for r in prior):
                raise HTTPException(409,"Önce açık bulguların onarımlarını tamamlayın.")
            stamp=now_local()
            if stamp<car[5]:
                raise HTTPException(422,"Kontrol üretimden önce olamaz. Bilgisayarın tarih ve saatini kontrol edin.")
            if car[8] and stamp<=car[8]:
                raise HTTPException(422,"Yeni kontrol bir öncekinden sonra olmalıdır. Bir saniye bekleyip tekrar deneyin veya bilgisayar saatini kontrol edin.")
            if any(r[6]>stamp for r in prior):
                raise HTTPException(422,"Tekrar kontrolü onarımın bitişinden önce yapılamaz.")
            if data.sicil not in {r[0] for r in rows(cur,"K05")}:
                raise HTTPException(422,"Aktif bir denetçi seçin.")
            zones={r[0] for r in rows(cur,"K06")}
            kinds={r[0] for r in rows(cur,"K07")}
            merged={}
            for b in data.bulgular:
                if b.bolge not in zones or b.tur not in kinds:
                    raise HTTPException(422,"Bölge veya kusur türü geçersiz.")
                key=(b.bolge,b.tur)
                count,level=merged.get(key,(0,0))
                if count+b.adet>32767:
                    raise HTTPException(422,"Aynı bölge ve türde toplam adet 32.767 sınırını aşıyor.")
                merged[key]=(count+b.adet,max(level,b.seviye))
            if data.prova:
                return {"mesaj":f"Prova başarılı. {data.sira}. kontrol için {len(merged)} bulgu satırı oluşur. Veri yazılmadı."}
            # I07–I09. Kontrol, bulgular ve fotoğraf bağlantısı birlikte kaydedilir.
            cur.execute("""INSERT INTO dbo.Kontrol(AracNo,Sira,KontrolAni,Sicil)
                        OUTPUT INSERTED.KontrolID VALUES (?,?,?,?)""",
                        no,data.sira,stamp,data.sicil)
            cid=cur.fetchone()[0]
            for (zone,kind),(count,level) in merged.items():
                cur.execute("""INSERT INTO dbo.Bulgu(KontrolID,TurKodu,BolgeKodu,Seviye,Adet)
                               VALUES (?,?,?,?,?)""",cid,kind,zone,level,count)
            if jpeg:
                PHOTO_DIR.mkdir(exist_ok=True)
                name=uuid.uuid4().hex+".jpg"
                path=PHOTO_DIR/name
                with path.open("xb") as f:
                    created=path
                    f.write(jpeg)
                cur.execute("INSERT INTO dbo.Fotograf(KontrolID,DosyaYolu,Aciklama) VALUES (?,?,?)",
                            cid,"KaliteFotograflari/"+name,data.aciklama or None)
    except Exception as exc:
        if created:
            created.unlink(missing_ok=True)
        if isinstance(exc,OSError):
            raise HTTPException(500,"Fotoğraf kaydedilemedi. Proje klasörü yazma iznini kontrol edin.") from exc
        raise
    return {"mesaj":f"{no} · {data.sira}. kontrol kaydedildi.", "kontrol_id":cid,"zaman":stamp}

@app.post("/api/kalite/{no}/onarim", dependencies=[Depends(local_change)])
def repair_car(no:str,data:OnarimForm):
    check_size(data.islem,120)
    with database() as cur:
        car,prior=current(cur,no.upper().strip())
        if not any(r[0]==data.bulgu_id and r[6] is None for r in prior):
            raise HTTPException(409,"Bu araca ait açık bir bulgu seçin. Listeyi yenileyin.")
        stamp=now_local()
        if stamp<car[8]:
            raise HTTPException(422,"Onarım bitişi kontrol tarihinden önce olamaz.")
        if data.prova:
            return {"mesaj":"Onarım provası başarılı. Veri yazılmadı."}
        # I10. Tek bir bulgu satırının tüm adetleri için toplam maliyeti yaz.
        cur.execute("INSERT INTO dbo.Onarim(BulguID,BitisAni,Islem,MaliyetTL) VALUES (?,?,?,?)",
                    data.bulgu_id,stamp,data.islem,data.tutar)
    return {"mesaj":"Onarım kaydedildi. Kontrol geçmişi korundu.","zaman":stamp}


@app.get("/tanimlar.js")
def definitions_script():
    return FileResponse(HERE / "tanimlar.js", media_type="text/javascript", headers={"Cache-Control":"no-cache"})

if __package__:
    from .tanimlar import register
else:
    from tanimlar import register
register(app,database,local_change)
