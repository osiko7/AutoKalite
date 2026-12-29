"""Sabit yönetim sorguları ve form kuralları. Tanım kodları güncellenemez."""
import re
from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field, ConfigDict

# Yalnızca geliştiricinin tanımladığı tablo ve alan adları SQL metnine girebilir.
# Kod, ad ve diğer tüm kullanıcı değerleri ODBC parametreleridir.
TABLES = {
    "T01": ("Model", "ModelKodu", ("ModelAdi",), "UretimPartisi"),
    "T02": ("Hat", "HatKodu", ("HatAdi",), "UretimPartisi"),
    "T03": ("Vardiya", "VardiyaKodu", ("VardiyaAdi",), "UretimPartisi"),
    "T04": ("Personel", "Sicil", ("Rumuz", "Aktif"), "Kontrol"),
    "T05": ("HataTuru", "TurKodu", ("TurAdi",), "Bulgu"),
    "T06": ("UretimPartisi", "PartiNo", ("ModelKodu", "HatKodu", "VardiyaKodu"), "Arac")
}
LENGTH = {"T01":50,"T02":50,"T03":30,"T04":40,"T05":60}

def statements(kind):
    if kind not in TABLES:
        raise HTTPException(404, "Tanım türü bulunamadı.")
    table,pk,cols,dependant=TABLES[kind]
    cols_all=", ".join((pk,*cols))
    return {
        "insert": f"INSERT INTO dbo.{table} ({cols_all}) VALUES ({', '.join(['?']*(1+len(cols)))})",
        "update": f"UPDATE dbo.{table} SET {', '.join(c+'=?' for c in cols)} WHERE {pk}=?",
        "delete": f"DELETE FROM dbo.{table} WHERE {pk}=?",
        "lock": f"SELECT {pk} FROM dbo.{table} WITH (UPDLOCK,HOLDLOCK) WHERE {pk}=?",
        "linked": f"SELECT COUNT(*) FROM dbo.{dependant} WITH (UPDLOCK,HOLDLOCK) WHERE {pk}=?"
    }

class Item(BaseModel):
    model_config=ConfigDict(str_strip_whitespace=True,extra="forbid")
    kod:str=Field(min_length=1,max_length=20)
    ad:str=Field(default="",max_length=60)
    aktif:bool=Field(default=True,strict=True)
    model:str=Field(default="",max_length=10)
    hat:str=Field(default="",max_length=10)
    vardiya:str=Field(default="",max_length=10)

def code(raw,limit=10):
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9-]*',raw) or len(raw)>limit:
        raise HTTPException(422, f"Kodu harf veya rakamla başlatın. En fazla {limit} karakter ve yalnızca Latin harfleri, rakamlar ve tire kullanın.")
    return raw.upper()

def values(kind,item):
    if kind=="T06":
        return (code(item.model),code(item.hat),code(item.vardiya))
    if not item.ad or len(item.ad.encode("utf-16-le"))//2>LENGTH[kind]:
        raise HTTPException(422,f"Ad alanı zorunludur. En fazla {LENGTH[kind]} karakter girin.")
    return (item.ad,int(item.aktif)) if kind=="T04" else (item.ad,)

def require_row(cur,queries,key,require_free):
    cur.execute(queries["lock"],key)
    if not cur.fetchone():
        raise HTTPException(404,"Kayıt bulunamadı. Listeyi yenileyin.")
    if require_free:
        cur.execute(queries["linked"],key)
        if cur.fetchone()[0]:
            raise HTTPException(409,"Bu kayıt başka kayıtlara bağlı. İşlem geçmişini korumak için değişiklik yapılamaz.")

def register(app,database,local_change):
    @app.post("/api/tanimlar/{kind}",status_code=201,dependencies=[Depends(local_change)])
    def create(kind:str,item:Item):
        sql=statements(kind)
        key=code(item.kod,20 if kind=="T06" else 10)
        args=values(kind,item)
        with database() as cur:
            cur.execute(sql["insert"],key,*args)
        return {"mesaj":f"{key} eklendi."}

    @app.put("/api/tanimlar/{kind}/{key}",dependencies=[Depends(local_change)])
    def change(kind:str,key:str,item:Item):
        sql=statements(kind)
        key=code(key,20 if kind=="T06" else 10)
        if key!=item.kod.upper():
            raise HTTPException(422,"Tanım kodu değiştirilemez.")
        args=values(kind,item)
        with database() as cur:
            require_row(cur,sql,key,kind=="T06")
            cur.execute(sql["update"],*args,key)
        return {"mesaj":f"{key} güncellendi."}

    @app.delete("/api/tanimlar/{kind}/{key}",dependencies=[Depends(local_change)])
    def remove(kind:str,key:str):
        sql=statements(kind)
        key=code(key,20 if kind=="T06" else 10)
        with database() as cur:
            require_row(cur,sql,key,True)
            cur.execute(sql["delete"],key)
        return {"mesaj":f"{key} silindi."}
