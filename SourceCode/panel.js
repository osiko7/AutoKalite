'use strict'
const $=id=>document.getElementById(id)
const fmt=(v,d=2)=>v==null?'—':Number(v).toLocaleString('tr-TR',{maximumFractionDigits:d})
const pct=v=>v==null?'—':'%'+fmt(v)
const tl=v=>fmt(v)+' ₺'
const dateStr=t=>new Date(t).toLocaleString('tr-TR',{dateStyle:'short',timeStyle:'medium'})
const esc=v=>String(v??'—').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const paths={
 grid:'M3 3H10V10H3Z M14 3H21V10H14Z M3 14H10V21H3Z M14 14H21V21H14Z',
 car:'M3 17V11L6 5H18L21 11V17H3 M3 11H21 M6 14H8 M16 14H18 M5 17V20 M19 17V20',
 db:'M3 6C3 1 21 1 21 6S3 11 3 6V18C3 23 21 23 21 18V6 M3 12C3 17 21 17 21 12',
 printer:'M6 8V3H18V8 M6 17H2V8H22V17H18 M6 13H18V21H6Z',
 refresh:'M20 10A8 8 0 1 0 19 16 M20 4V10H14',plus:'M12 4V20M4 12H20',
 download:'M12 3V15M7 10L12 15L17 10M4 15V21H20V15',x:'M6 6L18 18M6 18L18 6',
 search:'M17 10A7 7 0 1 1 3 10A7 7 0 1 1 17 10M15 15L21 21',play:'M5 3L20 12L5 21Z',
 wait:'M21 12A9 9 0 1 1 3 12A9 9 0 1 1 21 12M12 6V12L16 15',
 checked:'M9 5V3H15V7H9Z M9 5H5V21H19V5H15 M9 13L11 15L15 11',
 pass:'M21 12A9 9 0 1 1 3 12A9 9 0 1 1 21 12M8 12L11 15L16 9',
 fail:'M12 3L22 21H2Z M12 10V14 M12 17V17.3',
 percent:'M5 19L19 5M9 7A2 2 0 1 1 5 7A2 2 0 1 1 9 7 M19 17A2 2 0 1 1 15 17A2 2 0 1 1 19 17',
 pen:'M4 16L16 4L20 8L8 20H4Z M14 6L18 10',
 bin:'M3 6H21 M9 6V3H15V6 M5 6L6 21H18L19 6M10 10V17M14 10V17'
}
const glyph=key=>`<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[key]}"/></svg>`
document.querySelectorAll('[data-icon]').forEach(n=>n.insertAdjacentHTML('afterbegin',glyph(n.dataset.icon)))
const empty=(t='Bu seçimde veri yok.')=>`<p class="empty">${esc(t)}</p>`
const badge=v=>v==null?'<span class="status wait">Bekliyor</span>':v?'<span class="status fail">Kusurlu</span>':'<span class="status pass">Geçti</span>'
const showError=(t,id='error')=>{$(id).hidden=!t;$(id).textContent=t||''}
let timer
function notify(s){clearTimeout(timer);$('toast').hidden=false;$('toast').textContent=s;timer=setTimeout(()=>$('toast').hidden=true,4500)}
async function api(path, method='GET',body){
 const args={method,cache:'no-store',headers:{'X-AutoKalite':'panel-v3'}}
 if(body){args.body=JSON.stringify(body);args.headers['Content-Type']='application/json'}
 let res
 try{res=await fetch('/api/'+path,args)}catch{
  $('net').textContent='Sunucu kapalı';$('net').className='down';throw Error('Yerel sunucuya ulaşılamıyor. Uvicorn terminalini kontrol edin.')
 }
 if(res.status>=500){$('net').textContent='İşlem hatası';$('net').className='down'}
 const data=await res.json().catch(()=>({}))
 if(!res.ok)throw Error(typeof data.detail==='string'?data.detail:'İşlem tamamlanamadı. Girdi ve sunucu kayıtlarını kontrol edin.')
 if(path!=='katalog'){$('net').textContent='SQL Server bağlı';$('net').className='ok'}
 return data
}
function csv(x,name){
 if(!x)return
 const quote=v=>{let s=String(v??'');if(typeof v==='string'&&/^[\s]*[=+@-]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'}
 const txt=[x.sutunlar,...x.satirlar].map(r=>r.map(quote).join(';')).join('\r\n')
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob(['\uFEFF'+txt],{type:'text/csv;charset=utf-8'}))
 a.download='AutoKalite_'+name+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500)
}
const metrics=(r)=>'<div class="stats">'+[
 ['Üretilen','car','#3860b5'],['Kontrol edilen','checked','#316889'],['Bekleyen','wait','#ac6509'],
 ['İlk kusurlu','fail','#c74540'],['İlk geçen','pass','#087869'],['Kusur oranı','percent','#6949b7']
].map(([n,i,c],j)=>`<div class="stat"><div class="row">${n}<span class="glyph" style="background:${c}13;color:${c}">${glyph(i)}</span></div><strong>${j===5?pct(r[j]):fmt(r[j])}</strong></div>`).join('')+'</div>'
function plot(code,title,note,html,cls=''){
 return `<section class="panel ${cls}"><div class="row"><h2>${title}</h2><button class="tag" data-q="${code}" title="SQL analizini aç">${code} ↗</button></div><p class="muted">${esc(note)}</p><div class="chart">${html}</div></section>`
}
function curve(rows){
 if(!rows.length)return empty('Bu dönemde ilk kontrol kaydı yok.')
 const max=Math.max(5,Math.ceil(Math.max(...rows.map(r=>+r[4]))/4)*4)
 const W=Math.max(500,rows.length*79),X=i=>rows.length===1?W/2:55+i*(W-95)/(rows.length-1),Y=v=>176-v/max*145
 const coords=rows.map((r,i)=>X(i)+','+Y(r[4])).join(' ')
 const grid=Array.from({length:5},(_,i)=>`<path d="M40 ${Y(i*max/4)} H${W-15}" stroke="#e0e8f2" stroke-dasharray="4 4"/><text x="32" y="${Y(i*max/4)+4}" text-anchor="end" fill="#63778c">${pct(i*max/4)}</text>`).join('')
 const pts=rows.map(([yr,mo,total,bad,v],i)=>{
  const label=new Date(yr,mo-1,1).toLocaleDateString('tr-TR',{month:'short',...(rows[0][0]!==rows.at(-1)[0]?{year:'2-digit'}:{})})
  return `<g><title>${label} · ${bad} / ${total} kusurlu</title><circle cx="${X(i)}" cy="${Y(v)}" r="5" fill="white" stroke="#2d61cf" stroke-width="3"/><text x="${X(i)}" y="${Y(v)-13}" fill="#203e6e" font-weight="600">${pct(v)}</text><text x="${X(i)}" y="198" fill="#5d7087">${label}</text></g>`
 }).join('')
 return `<div class="curve"><svg style="min-width:${W*.8}px" viewBox="0 0 ${W} 208" font-size="12" text-anchor="middle" role="img" aria-label="Aylık kusur yüzdeleri"><defs><linearGradient id="shade" x2="0" y2="1"><stop stop-color="#5385ed" stop-opacity=".28"/><stop offset="1" stop-color="#5385ed" stop-opacity=".02"/></linearGradient></defs>${grid}<polygon points="${X(0)},176 ${coords} ${X(rows.length-1)},176" fill="url(#shade)"/><polyline points="${coords}" stroke="#2d61cf" fill="none" stroke-width="3" stroke-linejoin="round"/>${pts}</svg></div>`
}
function donut(r){
 if(!r[0])return empty('Bu dönemde araç üretilmemiş.')
 const parts=[['Geçti',r[4],'#0b907b'],['Kusurlu',r[3],'#e06356'],['Bekliyor',r[2],'#edb449']]
 let a=0
 const stops=parts.map(([,v,c])=>{const s=a;a+=360*v/r[0];return c+' '+s+'deg '+a+'deg'})
 return `<div class="ringRow"><div class="ring" style="background:conic-gradient(${stops.join(',')})"><div><b>${fmt(r[0])}</b>araç</div></div><div class="legend">${parts.map(([l,v,c])=>`<div class="row"><span><i style="background:${c}"></i>${l}</span><b>${fmt(v)}</b></div>`).join('')}</div></div>`
}
function heat(rows){
 if(!rows.length)return empty('En az 10 kontrol içeren grup bulunamadı.')
 const lines=[...new Set(rows.map(r=>r[0]))].sort()
 const shifts=['Sabah','Akşam','Gece',...new Set(rows.map(r=>r[1]).filter(x=>!['Sabah','Akşam','Gece'].includes(x)))]
 return `<div class="heat" style="grid-template-columns:auto repeat(${shifts.length},minmax(54px,1fr))"><span></span>${shifts.map(x=>'<small>'+esc(x)+'</small>').join('')}${lines.map(line=>'<small>'+esc(line)+'</small>'+shifts.map(shift=>{
  const r=rows.find(row=>row[0]===line&&row[1]===shift)
  if(!r)return '<div title="Yetersiz veri">—</div>'
  let c=Math.min(1,+r[4]/30)
  return `<div title="${r[3]} / ${r[2]} kusurlu" style="background:hsl(209 60% ${98-65*c}%);color:${c>.6?'white':'#143852'}">${pct(r[4])}</div>`
 }).join('')).join('')}</div>`
}
function bars(rows){
 const max=Math.max(1,...rows.map(r=>Number(r[1])))
 return rows.map(([name,cost,n])=>`<div class="bar" title="${n} onarım"><div class="row">${esc(name)}<b>${tl(cost)}</b></div><div><i style="width:${100*cost/max}%"></i></div></div>`).join('')||empty('Kayıtlı onarım yok.')
}
function cols(rows){
 if(!rows.length)return empty('İlk kontrolde kayıtlı kusur yok.')
 const max=Math.max(1,...rows.map(r=>r[1]))
 return '<div class="cols">'+rows.map(([n,v,c])=>`<div class="col" title="${c} araç"><b>${fmt(v)}</b><i style="height:${v/max*133}px"></i><span>${esc(n)}</span></div>`).join('')+'</div>'
}
let dashId=0,applied
const dates=id=>({bas:$(id+'1').value,son:$(id+'2').value})
// Sunucunun yerel saatini ekranda ilerlet. Kayda giden zamanı her zaman sunucu üretir.
let clockOffset=0,firstDay='',autoSql=true,shownDate='',lastPanelRead=0
function liveDate(){return new Date(Date.now()+clockOffset)}
function dayKey(t){
 const pad=n=>String(n).padStart(2,'0')
 return t.getFullYear()+'-'+pad(t.getMonth()+1)+'-'+pad(t.getDate())
}
function autoRange(mode,today,first){
 if(mode==='custom')return null
 const start={all:first&&first<=today?first:today,today:today,month:today.slice(0,7)+'-01',year:today.slice(0,4)+'-01-01'}
 return {bas:start[mode]||today,son:today}
}
function setPeriod(prefix,p){
 $(prefix+'1').value=p.bas;$(prefix+'2').value=p.son
}
function lockPeriod(){
 const custom=$('range').value==='custom'
 $('d1').readOnly=$('d2').readOnly=!custom
 $('dateNote').textContent=custom?'Özel dönem · İki tarih de dahildir.':'Üretim tarihine göre · Dakikada bir yenilenir.'
}
function tick(){
 const now=liveDate(), stamp=dateStr(now), today=dayKey(now)
 $('clockLine').textContent='Yerel saat · '+stamp
 if($('dlg').open&&!$('edit').hidden&&!current)$('made').value=stamp
 if(!$('kalite').hidden&&!$('qWorkspace').hidden){
  if(!$('qInspect').hidden)$('qWhen').value=stamp
  if(!$('qFix').hidden)$('qFinish').value=stamp
 }
 if(document.hidden||!firstDay)return
 if(!$('ozet').hidden&&$('range').value!=='custom'&&!panelBusy
     &&(today!==shownDate||Date.now()-lastPanelRead>=60000)){
  board(true)
 }
 if(!$('analiz').hidden&&autoSql&&$('s2').value!==today){
  setPeriod('s',autoRange('all',today,firstDay))
  if(!$('period').hidden)runQuery()
 }
}
async function syncCalendar(){
 const cal=await api('takvim')
 clockOffset=new Date(cal.simdi).getTime()-Date.now()
 firstDay=cal.ilk
 return cal.simdi.slice(0,10)
}
let panelBusy=false
async function board(quiet=false){
 const id=++dashId, mode=$('range').value
 panelBusy=true
 lockPeriod()
 showError()
 if(!quiet)$('board').innerHTML=empty('Kalite verileri alınıyor…')
 try{
  const today=await syncCalendar()
  if(dashId!==id)return
  const automatic=autoRange(mode,today,firstDay)
  if(automatic)setPeriod('d',automatic)
  shownDate=today
  const d=dates('d')
  if(!d.bas||!d.son||d.bas>d.son)throw Error('Başlangıç ve bitiş tarihlerini kontrol edin.')
  const x=await api('panel?'+new URLSearchParams(d))
  if(dashId!==id)return
  applied=d
  const r=x.A02[0],cost=x.D02.reduce((s,a)=>s+Number(a[1]),0),n=x.D03.reduce((s,a)=>s+a[1],0)
  $('board').innerHTML=metrics(r)+'<div class="grid">'+
   plot('D01','Aylık kusur oranı','İlk kontrole giren araçlarda kusurlu oranı',curve(x.D01),'wide')+
   plot('A02','İlk kontrol dağılımı','Üretilen tüm araçların ilk durumu',donut(r),'pie')+
   plot('A03','Hat ve vardiya','Kusur oranı · en az 10 kontrol',heat(x.A03))+
   plot('D02','Onarım giderleri',tl(cost)+' toplam harcama',bars(x.D02))+
   plot('D03','Kusurlu bölgeler',fmt(n)+' fiziksel kusur · ilk kontrol',cols(x.D03))+
   '</div><p class="muted">Tüm grafikler araçların üretim tarihine göre süzülür. Grafik başlığındaki kod, ilgili SQL sorgusunu açar.</p>'
 }catch(e){
  if(id===dashId){showError(e.message);if(!quiet)$('board').replaceChildren()}
 }finally{
  if(id===dashId){panelBusy=false;lastPanelRead=Date.now()}
 }
}
$('dates').onsubmit=e=>{e.preventDefault();board()}
$('range').onchange=()=>{
 lockPeriod()
 if($('range').value!=='custom')board()
 else {dashId++;panelBusy=false;$('d1').focus()}
}
for(const id of ['d1','d2'])$(id).oninput=()=>{
 dashId++;panelBusy=false;$('board').innerHTML=empty('Yeni dönemi görmek için Uygula düğmesine basın.')
}
$('sAuto').onclick=async()=>{
 try{
  autoSql=true
  const day=await syncCalendar()
  if(!autoSql||$('analiz').hidden)return
  setPeriod('s',autoRange('all',day,firstDay));runQuery()
 }catch(e){showError(e.message)}
}
for(const id of ['s1','s2'])$(id).oninput=()=>{autoSql=false}
$('board').onclick=e=>{
 const key=e.target.closest('button')?.dataset.q
 if(key){autoSql=$('range').value==='all';$('s1').value=applied.bas;$('s2').value=applied.son;location.hash='analiz/'+key}
}
document.querySelectorAll('.print').forEach(b=>b.onclick=()=>window.print())

// SQL panelinde görünen parametreler sorguya göre değişir.
let cat=[],qId=0,report
function resetReport(){
 qId++;report=null;$('csv').disabled=true
 $('out').innerHTML=empty('Sonuçları görmek için Çalıştır düğmesine basın.')
}
function selectQuery(){
 const q=cat.find(c=>c.no===$('pick').value)
 $('purpose').textContent=q.amac;$('method').textContent=q.teknik;$('code').textContent=q.sql
 $('period').hidden=!q.tarihli;$('s1').disabled=$('s2').disabled=!q.tarihli
 $('searchArgs').hidden=q.no!=='Y01';$('carArg').hidden=!['Y02','K02','K03','K04'].includes(q.no)
 $('qCar').required=!$('carArg').hidden
 $('costArgs').hidden=q.no!=='A15'
 for(const field of ['costCar','costMin','costMax'])$(field).disabled=$('costArgs').hidden
 $('out').classList.toggle('costs',q.no==='A15')
 showError()
 resetReport()
}
function table(head,rows){
 return '<div class="scroll"><table><thead><tr>'+head.map(h=>'<th>'+esc(h)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(c=>'<td>'+c+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'
}
function reportParams(key){
 if(key==='A15'){
  const en_az=$('costMin').value.trim().replace(',','.')
  const en_cok=$('costMax').value.trim().replace(',','.')
  const price=/^[0-9]{1,10}(?:[.][0-9]{1,2})?$/
  if(!price.test(en_az)||!price.test(en_cok))throw Error('Tutarları binlik ayırıcı olmadan, en fazla iki ondalık basamakla girin. Örneğin 750,50.')
  if(Number(en_az)>Number(en_cok))throw Error('En düşük maliyet, en yüksek maliyeti aşamaz.')
  return {arac:$('costCar').value.trim().toUpperCase(),en_az,en_cok}
 }
 if(key==='Y01')return {ara:$('qTerm').value,durum:$('qStatus').value}
 if(!$('carArg').hidden)return {arac:$('qCar').value}
 return $('period').hidden?{}:dates('s')
}
function reportTable(key,x){
 if(key==='A15'){
  const titles=['Araç no','Kontrol','Bölge','Kusur türü','Yapılan işlem','Maliyet','Onarım bitişi']
  return table(titles,x.satirlar.map(([no,seq,zone,kind,work,cost,ended])=>
   [esc(no),esc(seq),esc(zone),esc(kind),esc(work),tl(cost),dateStr(ended)]))
 }
 return table(x.sutunlar,x.satirlar.map(r=>r.map(v=>typeof v==='number'?fmt(v,4):esc(v))))
}
async function runQuery(){
 const key=$('pick').value
 resetReport();showError()
 const id=qId
 $('out').innerHTML=empty('Sorgu çalışıyor…')
 try{
  const p=reportParams(key)
  const x=await api('analiz/'+key+'?'+new URLSearchParams(p))
  if(id!==qId)return
  report=x;$('csv').disabled=!x.adet
  $('out').innerHTML='<div class="row"><h2>'+key+' · Sonuçlar</h2><b>'+fmt(x.adet)+' kayıt</b></div>'+
   (x.adet?reportTable(key,x):empty(key==='A15'?'Bu aralıkta eşleşen onarım bulunamadı.':'Bu seçimde veri yok.'))
 }catch(e){if(id===qId)$('out').innerHTML=empty(e.message)}
}
$('execute').onsubmit=e=>{e.preventDefault();runQuery()}
$('execute').oninput=resetReport
$('pick').onchange=()=>{history.replaceState(null,'','#analiz/'+$('pick').value);selectQuery()}
$('csv').onclick=()=>csv(report,$('pick').value)

// Araç sonuçları SQL'den gelir. 12 satırlık sayfalama yalnız görünümü değiştirir.
const pageSize=12
let cars,carId=0,page=0,current=null,writing=false
function drawCars(){
 const n=cars.adet;page=Math.min(Math.max(0,Math.ceil(n/pageSize)-1),Math.max(0,page))
 const start=page*pageSize, visible=cars.satirlar.slice(start,start+pageSize)
 const list=visible.map(([no,part,model,line,shift,color,t,failed],i)=>{
  const j=i+start
  const view=`<button class="subtle" data-i="${j}" data-action="view" title="Kontrol geçmişini aç">${esc(no)}</button>`
  const act=`<div class="act"><a class="toControl" href="#kalite/${encodeURIComponent(no)}" title="Kalite kontrol ekranını aç">Kontrol</a><button class="light icon" data-action="edit" data-i="${j}" aria-label="Düzenle" title="Düzenle">${glyph('pen')}</button><button class="light icon remove" data-i="${j}" data-action="delete" aria-label="Sil" ${failed==null?'title="Sil"':'disabled title="Kontrol geçmişi var"'}>${glyph('bin')}</button></div>`
  return [view,esc(model),esc(color),esc(part),esc(line)+' · '+esc(shift),dateStr(t),badge(failed),act]
 })
 $('cars').innerHTML=`<div class="row"><b>${fmt(n)} araç</b><div class="tools"><button class="light icon" id="prev" aria-label="Önceki sayfa" ${page===0?'disabled':''}>‹</button><span class="muted">${page+1} / ${Math.max(1,Math.ceil(n/pageSize))}</span><button id="next" aria-label="Sonraki sayfa" class="light icon" ${start+pageSize>=n?'disabled':''}>›</button></div></div>`+
 (n?table(['Araç no','Model','Renk','Parti','Hat · Vardiya','Üretim','Son durum','İşlem'],list):empty('Eşleşen araç yok.'))+
 '<p class="muted">Geçmişi görmek için araç numarasına tıklayın. Kontrolü bulunan araçlar silinemez.</p>'
 $('prev').onclick=()=>{page--;drawCars()};$('next').onclick=()=>{page++;drawCars()}
}
async function listCars(first=true){
 const id=++carId
 showError();$('carCsv').disabled=true;$('cars').innerHTML=empty('Araçlar alınıyor…')
 try{
  const x=await api('analiz/Y01?'+new URLSearchParams({ara:$('term').value,durum:$('status').value}))
  if(id!==carId)return
  if(first)page=0
  cars=x;drawCars();$('carCsv').disabled=!x.adet
 }catch(e){if(id===carId)$('cars').innerHTML=empty(e.message)}
}
$('carCsv').onclick=()=>csv(cars,'Araclar')
$('find').onsubmit=e=>{e.preventDefault();listCars()}
$('find').oninput=()=>{carId++;$('carCsv').disabled=true;$('cars').innerHTML=empty('Sonuçları yenilemek için Ara düğmesine basın.')}
$('clear').onclick=()=>{$('find').reset();listCars()}
$('status').onchange=()=>listCars()

const dlg=$('dlg')
let dialogId=0
function popup(name,title,row){
 current=row;dialogId++;showError('','modalError')
 for(const k of ['remove','edit','details'])$(k).hidden=k!==name
 $('dt').textContent=title
 dlg.showModal()
 return dialogId
}
async function carHistory(row){
 const id=popup('details',row[0]+' · Kontrol geçmişi',row)
 $('details').innerHTML=empty('Kayıtlar alınıyor…')
 try{
  const x=await api('analiz/Y02?arac='+encodeURIComponent(row[0]))
  if(dialogId!==id)return
  const groups=new Map()
  x.satirlar.forEach(r=>{if(!groups.has(r[0]))groups.set(r[0],[]);groups.get(r[0]).push(r)})
  $('details').innerHTML=`<a class="toControl" href="#kalite/${encodeURIComponent(row[0])}">Kalite kontrol ve fotoğraflar →</a><p class="muted">${esc(row[2])} · ${esc(row[5])} · ${esc(row[3])} · ${esc(row[4])}</p>`+
  ([...groups.values()].map(g=>{
   const [seq,when,who,fault]=g[0]
   return `<div class="history"><div class="row"><h3>${seq}. kontrol</h3>${badge(fault?1:0)}</div><span class="muted">${dateStr(when)} · ${esc(who)}</span>`+
   (fault?g.map(([, , ,kind,zone,lvl,count,fix,money,end])=>`<article><b>${esc(zone)} · ${esc(kind)}</b><p>${count} adet · Seviye ${lvl}</p><p>${fix?esc(fix)+' · '+tl(money)+' · '+dateStr(end):'Onarım kaydı yok'}</p></article>`).join(''):'<p>Kusur kaydı yok.</p>')+'</div>'
  }).join('')||empty('Araç ilk kontrolü bekliyor.'))
 }catch(e){if(dialogId===id)$('details').innerHTML=empty(e.message)}
}
const localNow=()=>dateStr(liveDate())
async function openForm(row=null){
 const id=popup('edit',row?'Aracı düzenle':'Yeni araç',row), locked=row?.[7]!=null
 $('save').disabled=true;$('num').readOnly=!!row;$('num').value=row?.[0]||''
 $('made').value=row?dateStr(row[6]):localNow()
 $('color').value=row?.[5]||'';$('batch').innerHTML='<option value="">Parti seçin</option>'
 $('batch').disabled=locked
 $('formNote').textContent=locked?'Kontrol geçmişi korunur. Yalnızca rengi değiştirebilirsiniz.':row?'İlk üretim zamanı korunur.':'Üretim zamanı kayıt anında belirlenir. Model, hat ve vardiya seçilen partiden alınır.'
 try{
  const x=await api('analiz/Y03')
  if(dialogId!==id)return
  for(const p of x.satirlar)$('batch').add(new Option(p.join(' · '),p[0]))
  $('batch').value=row?.[1]||'';$('save').disabled=false
 }catch(e){if(dialogId===id)showError(e.message,'modalError')}
}
$('cars').onclick=e=>{
 const b=e.target.closest('[data-action]')
 if(!b)return
 const r=cars.satirlar[+b.dataset.i]
 if(b.dataset.action==='view')carHistory(r)
 if(b.dataset.action==='edit')openForm(r)
 if(b.dataset.action==='delete' && r[7]==null){
  popup('remove','Araç silinsin mi?',r)
  $('confirmText').textContent=r[0]+' numaralı '+r[2]+' kaydı kalıcı olarak silinecek. Bu işlem geri alınamaz.'
  $('cancel').focus()
 }
}
$('add').onclick=()=>openForm()
$('cancel').onclick=$('close').onclick=()=>{if(!writing)dlg.close()}
dlg.oncancel=e=>{if(writing)e.preventDefault()}
async function write(method,body){
 if(writing)return
 writing=true
 $('save').disabled=$('confirm').disabled=true
 try{
  const path='araclar'+(method==='POST'?'':'/'+encodeURIComponent(current[0]))
  const response=await api(path,method,body)
  dlg.close();notify(response.mesaj+(response.zaman?' · '+dateStr(response.zaman):''))
  if(method!=='DELETE'){$('term').value=body.no;$('status').value='-1'}
  else $('find').reset()
  await listCars()
 }catch(e){showError(e.message,'modalError')}
 finally{writing=false;$('save').disabled=$('confirm').disabled=false}
}
$('confirm').onclick=()=>write('DELETE')
$('edit').onsubmit=e=>{
 e.preventDefault()
 const body={no:$('num').value.trim().toUpperCase(),parti:$('batch').value,renk:$('color').value.trim()}
 if(!body.renk||!body.no||!body.parti)return showError('Tüm alanları doldurun.','modalError')
 write(current?'PUT':'POST',body)
}
let routeId=0
async function route(){
 const id=++routeId
 const [name,key]=location.hash.slice(1).split('/')
 const active=['arac','kalite','tanim','analiz'].includes(name)?name:'ozet'
 for(const n of ['arac','kalite','tanim','analiz','ozet'])$(n).hidden=n!==active
 document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#'+active))
 if(dlg.open&&!writing)dlg.close()
 if($('defDialog').open)$('defDialog').close()
 dashId++;carId++;qId++;showError();window.scrollTo(0,0)
 if(active==='ozet')return board()
 if(active==='arac')return listCars()
 if(active==='kalite')return loadQuality(key)
 if(active==='tanim')return showDefinitions()
 try{
  if(autoSql||!$('s1').value||!$('s2').value){
   const day=await syncCalendar()
   if(id!==routeId)return
   setPeriod('s',autoRange('all',day,firstDay))
  }
  if(!cat.length){
   cat=await api('katalog')
   $('pick').replaceChildren(...cat.map(q=>new Option(q.no+' · '+q.ad,q.no)))
  }
  if(id!==routeId)return
  $('pick').value=cat.some(c=>c.no===key)?key:'A02';selectQuery();runQuery()
 }catch(e){showError(e.message)}
}
window.addEventListener('hashchange',route)
window.addEventListener('DOMContentLoaded',()=>{
 tick()
 setInterval(tick,1000)
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)tick()})
 route()
})
