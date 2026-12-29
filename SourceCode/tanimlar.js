'use strict'
const defLabels={T01:'Model',T02:'Üretim hattı',T03:'Vardiya',T04:'Denetçi',T05:'Kusur türü',T06:'Üretim partisi'}
let defList=[], defKind='', defId=0, defBusy=false, defEdit=null
function drawDefinitions(){
 const key=defKind, term=$('defFind').value.trim().toLocaleLowerCase('tr')
 const columns=key==='T06'?['Parti','Model','Hat','Vardiya','Araç']:key==='T04'?['Sicil','Rumuz','Durum','Kontrol']:['Kod','Ad',key==='T05'?'Bulgu':'Parti']
 const rows=[]
 defList.forEach((r,i)=>{
  if(term&&!r.slice(0,-1).join(' ').toLocaleLowerCase('tr').includes(term))return
  const cells=r.map(esc), linked=Number(r.at(-1))>0
  if(key==='T04')cells[2]=r[2]?'Aktif':'Pasif'
  const button=(del,disabled)=>'<button class="light icon" data-row="'+i+'" data-action="'+(del?'delete':'edit')+'" title="'+(disabled?'Bağlı kayıt var':del?'Sil':'Düzenle')+'" aria-label="'+esc(r[0])+(del?' sil':' düzenle')+'" '+(disabled?'disabled':'')+'>'+glyph(del?'bin':'pen')+'</button>'
  cells.push('<div class="tools">'+button(false,key==='T06'&&linked)+button(true,linked)+'</div>')
  rows.push(cells)
 })
 $('defRows').innerHTML='<strong>'+fmt(rows.length)+' kayıt</strong>'+(rows.length?table([...columns,'İşlem'],rows):'<p>Bu aramayla eşleşen kayıt yok.</p>')
}
async function showDefinitions(){
 const token=++defId, key=$('defKey').value
 $('defNew').disabled=true
 $('defQ').href='#analiz/'+key
 $('defRows').textContent='Kayıtlar yükleniyor…'
 defKind=key;defList=[];showError()
 try{
  const data=await api('analiz/'+key)
  if(token!==defId||$('tanim').hidden)return
  defList=data.satirlar
  drawDefinitions();$('defNew').disabled=false
 }catch(e){if(token===defId&&!$('tanim').hidden){$('defRows').textContent='';showError(e.message)}}
}
$('defFind').oninput=drawDefinitions
$('defReload').onclick=showDefinitions
$('defKey').onchange=()=>{$('defFind').value='';showDefinitions()}
$('defNew').onclick=()=>openDefinition(null,false)
$('defRows').onclick=e=>{
 const b=e.target.closest('button[data-row]')
 if(b&&!b.disabled)openDefinition(defList[+b.dataset.row],b.dataset.action==='delete')
}
const defChoices=['defModel','defLine','defShift']
async function openDefinition(row,del){
 if(defBusy)return
 const key=defKind, batch=key==='T06', token=defId
 defEdit={key,row,del}
 $('defTitle').textContent=defLabels[key]+' · '+(del?'Kaydı sil':row?'Düzenle':'Yeni kayıt')
 $('defCode').readOnly=!!row;$('defCode').maxLength=batch?20:10;$('defCode').value=row?.[0]||''
 $('defNameBox').hidden=batch||del
 $('defNameLabel').textContent=key==='T04'?'Rumuz':'Ad'
 $('defName').required=!batch&&!del;$('defName').maxLength=({T01:50,T02:50,T03:30,T04:40,T05:60})[key]||60
 $('defName').value=row&&!batch?row[1]:''
 $('defActiveBox').hidden=key!=='T04'||del
 $('defActive').value=!row||row[2]?'1':'0'
 $('defBatch').hidden=!batch||del
 $('defWarn').textContent=del?'Bu kayıt kalıcı olarak silinecek. Onaylıyor musunuz?':row?'Kayıt kodu değiştirilemez.':'Yeni ve benzersiz bir kod girin.'
 $('defSave').textContent=del?'Silme işlemini onayla':'Kaydet'
 $('defSave').disabled=batch&&!del
 showError('','defError')
 for(const id of defChoices){$(id).replaceChildren();$(id).required=batch&&!del}
 $('defDialog').showModal()
 const edit=defEdit
 if(batch&&!del){
  try{
   const out=await Promise.all(['T01','T02','T03'].map(k=>api('analiz/'+k)))
   if(token!==defId||defEdit!==edit||!$('defDialog').open)return
   out.forEach((data,i)=>{
    const s=$(defChoices[i])
    s.add(new Option('Seçin',''))
    data.satirlar.forEach(r=>s.add(new Option(r[0]+' · '+r[1],r[0])))
    if(row)s.value=row[i+1]
   })
   $('defSave').disabled=false
  }catch(e){if(edit===defEdit)showError(e.message,'defError')}
 }
}
$('defClose').onclick=()=>{if(!defBusy)$('defDialog').close()}
$('defDialog').oncancel=e=>{if(defBusy)e.preventDefault()}
$('defForm').onsubmit=async e=>{
 e.preventDefault()
 if(defBusy||$('defSave').disabled)return
 const {key,row,del}=defEdit, kod=$('defCode').value.trim()
 const body=key==='T06'?{kod,model:$('defModel').value,hat:$('defLine').value,vardiya:$('defShift').value}:{kod,ad:$('defName').value.trim(),aktif:$('defActive').value==='1'}
 defBusy=true;$('defSave').disabled=true;showError('','defError')
 try{
  const out=await api('tanimlar/'+key+(row?'/'+encodeURIComponent(row[0]):''),del?'DELETE':row?'PUT':'POST',del?undefined:body)
  $('defDialog').close();notify(out.mesaj)
  if(!$('tanim').hidden&&key===defKind){$('defFind').value='';await showDefinitions()}
 }catch(err){showError(err.message,'defError')}
 finally{defBusy=false;$('defSave').disabled=false}
}
