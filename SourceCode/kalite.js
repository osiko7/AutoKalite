'use strict'
// Aynı sayfadaki panel.js, api(), esc(), localNow() ve ortak biçimlendiricileri sağlar.
let optionsQ=null, recordQ=null, phaseQ=0, drafts=[], qToken=0, posting=false, previewUrl=null
const phases=['İlk kontrol','Onarım bekliyor','Tekrar kontrol']
const stateOf=d=>d.arac[7]==null?0:d.arac[9]===0?3:d.bulgular.some(b=>b[6]==null)?1:2
const labelOf=(rows,key)=>rows.find(x=>x[0]===key)?.[1]||key
function noteQ(text='',bad=false){
 const area=$('qFeedback')
 area.hidden=!text;area.textContent=text;area.className=bad?'bad':''
 if(text)area.scrollIntoView({block:'nearest'})
}
function fillSelect(id,list,prompt){
 $(id).replaceChildren(new Option(prompt,''),...list.map(([k,n])=>new Option(n,k)))
}
function showQueue(phase){
 phaseQ=phase
 const rows=optionsQ.kuyruk
 $('qCounts').innerHTML=phases.map((name,i)=>`<button data-phase="${i}" aria-pressed="${phase===i}">${name}<strong>${fmt(rows.filter(r=>r[4]===i).length)}</strong></button>`).join('')
 const subset=rows.filter(r=>r[4]===phase)
 fillSelect('qList',subset.map(r=>[r[0],r[0]+' · '+r[1]+' · '+dateStr(r[2])]),subset.length?phases[phase]+' için araç seçin':'Bu sırada araç yok')
 if(recordQ&&subset.some(r=>r[0]===recordQ.arac[0]))$('qList').value=recordQ.arac[0]
}
function goQuality(no){
 if(posting||!no)return
 const target='#kalite/'+encodeURIComponent(no.trim().toUpperCase())
 if(location.hash===target)loadQuality(target.split('/')[1])
 else location.hash=target
}
$('qCounts').onclick=e=>{
 const b=e.target.closest('[data-phase]')
 if(!b||posting)return
 showQueue(+b.dataset.phase)
 $('qList').focus()
}
$('qLookup').onsubmit=e=>{e.preventDefault();goQuality($('qNo').value)}
$('qList').onchange=()=>goQuality($('qList').value)
$('qRefresh').onclick=()=>loadQuality(location.hash.split('/')[1])
function clearPhoto(){
 if(previewUrl)URL.revokeObjectURL(previewUrl)
 previewUrl=null
 $('qPreview').removeAttribute('src');$('qFile').value='';$('qCaption').value='';$('qMedia').hidden=true
}
$('qResetFile').onclick=clearPhoto
$('qFile').onchange=()=>{
 const f=$('qFile').files[0]
 if(!f){clearPhoto();return}
 if(f.size>4194304||!['image/png','image/jpeg'].includes(f.type)){
  clearPhoto();noteQ('En fazla 4 MB boyutunda JPEG veya PNG seçin.',true);return
 }
 if(previewUrl)URL.revokeObjectURL(previewUrl)
 previewUrl=URL.createObjectURL(f)
 $('qPreview').src=previewUrl;$('qMedia').hidden=false;noteQ()
}
function file64(f){
 return new Promise((resolve,reject)=>{
  const read=new FileReader()
  read.onload=()=>resolve(read.result.split(',')[1])
  read.onerror=()=>reject(Error('Fotoğraf okunamadı. Dosyayı tekrar seçin.'))
  read.readAsDataURL(f)
 })
}
function historyHtml(d){
 const timeline=new Map()
 for(const row of d.gecmis){
  if(!timeline.has(row[0]))timeline.set(row[0],[])
  timeline.get(row[0]).push(row)
 }
 if(!timeline.size)return empty('Henüz kontrol yapılmadı.')
 return [...timeline.values()].reverse().map(group=>{
  const [n,t,worker,first]=group[0]
  const photos=d.fotograflar.filter(p=>p[0]===n).map(([,id,cap])=>
    `<figure><a target="_blank" rel="noopener" href="/api/fotograf/${Number(id)}"><img class="qImg" alt="Kontrol fotoğrafı" src="/api/fotograf/${Number(id)}"></a><figcaption class="muted">${esc(cap||'Kontrol fotoğrafı')}</figcaption></figure>`).join('')
  const details=first?group.map(([, , ,kind,zone,lvl,count,fix,money,end])=>
    `<article><b>${esc(zone)} · ${esc(kind)}</b><p>${count} adet · Seviye ${lvl}</p><p>${fix?esc(fix)+' · '+tl(money)+' · '+dateStr(end):'Onarım bekliyor'}</p></article>`).join(''):'<p>Kusur bulunmadı.</p>'
  return `<div class="history"><div class="row"><h3>${n}. kontrol</h3>${badge(first?1:0)}</div><span class="muted">${dateStr(t)} · ${esc(worker)}</span>${details}${photos}</div>`
 }).join('')
}
function drawRecord(){
 const d=recordQ,[no,color,model,line,shift,made,,last]=d.arac,stage=stateOf(d)
 $('qWorkspace').hidden=false;$('qWelcome').hidden=true
 $('qInspect').reset();$('qFix').reset();drafts=[];clearPhoto()
 $('qNo').value=no
 $('qOverview').innerHTML=`<div class="row"><h2>${esc(no)} · ${esc(model)}</h2><span class="status ${['wait','fail','wait','pass'][stage]}">${['İlk kontrol bekliyor','Onarım bekliyor','Tekrar kontrol bekliyor','Kontrolden geçti'][stage]}</span></div><p class="muted">${esc(color)} · ${esc(line)} · ${esc(shift)} · Üretim ${dateStr(made)}</p>`
 $('qHistory').innerHTML=historyHtml(d)
 $('qPass').hidden=stage!==3;$('qFix').hidden=stage!==1;$('qInspect').hidden=stage===1||stage===3
 if(stage===1){
  const list=d.bulgular.filter(x=>x[6]==null).map(([id,zone,kind,,n])=>[id,zone+' · '+kind+' · '+n+' adet'])
  fillSelect('qFinding',list,'Bulgu seçin')
  if(list.length===1)$('qFinding').selectedIndex=1
  $('qFinish').value=localNow()
 }else if(stage!==3){
  $('qTitle').textContent=last?((last+1)+'. kontrol · Onarım sonrası'):'İlk kontrol'
  fillSelect('qWorker',optionsQ.denetciler,'Denetçi seçin')
  fillSelect('qZone',optionsQ.bolgeler,'Bölge seçin')
  fillSelect('qKind',optionsQ.turler,'Tür seçin')
  $('qWhen').value=localNow()
  $('qFaults').hidden=true;$('qFile').disabled=!optionsQ.fotograf
  $('photoHelp').textContent=optionsQ.fotograf?'Bir JPEG veya PNG · en çok 4 MB ve 20 megapiksel':'Fotoğraf için Fotograf_Kur.cmd dosyasını çalıştırıp paneli yeniden başlatın.'
  renderItems()
 }
}
async function loadQuality(raw,feedback=''){
 const id=++qToken
 showError();noteQ();recordQ=null;clearPhoto();$('qWorkspace').hidden=true
 $('qWelcome').hidden=false;$('qWelcome').textContent='Kayıtlar alınıyor…'
 $('qNo').value='';$('qCounts').replaceChildren();$('qList').replaceChildren()
 try{
  const no=decodeURIComponent(raw||'').trim().toUpperCase()
  const data=await api('kalite')
  if(id!==qToken)return
  optionsQ=data;showQueue(phaseQ)
  if(!no){$('qWelcome').textContent='Bekleyen araçlardan birini seçin veya aracın numarasını yazın.';return}
  $('qNo').value=no
  const details=await api('kalite/'+encodeURIComponent(no))
  if(id!==qToken)return
  recordQ=details
  const state=stateOf(details)
  showQueue(state===3?phaseQ:state)
  drawRecord()
  if(feedback)notify(feedback)
 }catch(e){if(id===qToken)$('qWelcome').textContent=e.message}
}
function markZones(){
 document.querySelectorAll('#qMap [data-zone]').forEach(g=>{
  const k=g.dataset.zone, selected=$('qZone').value===k
  g.classList.toggle('selected',selected);g.classList.toggle('marked',drafts.some(d=>d.bolge===k))
  g.setAttribute('aria-pressed',String(selected))
 })
}
function chooseZone(e){
 const node=e.target.closest('[data-zone]')
 if(!node)return
 if(e.type==='keydown'&&![' ','Enter'].includes(e.key))return
 e.preventDefault();$('qZone').value=node.dataset.zone;markZones()
}
$('qMap').onclick=chooseZone
$('qMap').onkeydown=chooseZone
$('qZone').onchange=markZones
function renderItems(){
 $('qItems').innerHTML=drafts.length?drafts.map((r,i)=>
   `<div class="row"><div><b>${esc(labelOf(optionsQ.bolgeler,r.bolge))} · ${esc(labelOf(optionsQ.turler,r.tur))}</b><p>${r.adet} adet · Seviye ${r.seviye}</p></div><button class="subtle remove" type="button" data-index="${i}">Kaldır</button></div>`).join(''):'<p class="muted">Henüz bulgu eklenmedi.</p>'
 markZones()
}
$('qInspect').onchange=e=>{
 if(e.target.name==='qResult'){
  $('qFaults').hidden=e.target.value!=='kusurlu'
  if($('qFaults').hidden){
   if(drafts.length&&!window.confirm('Eklediğiniz bulgular temizlensin mi?')){
    document.querySelector('input[name="qResult"][value="kusurlu"]').checked=true
    $('qFaults').hidden=false;return
   }
   drafts=[];$('qQty').value=1;$('qZone').value='';$('qKind').value='';renderItems()
  }
  noteQ()
 }
}
$('qPlus').onclick=()=>{
 const bolge=$('qZone').value,tur=$('qKind').value,seviye=+$('qLevel').value,adet=+$('qQty').value
 if(!bolge||!tur||!Number.isInteger(adet)||adet<1||adet>32767){noteQ('Bölge ve kusur türünü seçip 1–32.767 arasında tam sayı girin.',true);return}
 const hit=drafts.find(r=>r.bolge===bolge&&r.tur===tur)
 if(hit){
  if(hit.adet+adet>32767){noteQ('Toplam adet 32.767 sınırını aşıyor.',true);return}
  hit.adet+=adet;hit.seviye=Math.max(hit.seviye,seviye)
 }else drafts.push({bolge,tur,seviye,adet})
 $('qQty').value='1';$('qLevel').value='1';$('qZone').value='';$('qKind').value=''
 renderItems();noteQ()
}
$('qItems').onclick=e=>{
 const b=e.target.closest('[data-index]')
 if(b){drafts.splice(Number(b.dataset.index),1);renderItems();noteQ()}
}
function setPosting(yes){
 posting=yes
 for(const el of [$('qInspect'),$('qFix'),$('qLookup'),$('qCounts'),$('qList'),$('qRefresh')])el.inert=yes
}
async function submitQuality(e){
 e.preventDefault()
 if(posting||!recordQ)return
 const no=recordQ.arac[0],token=qToken,inspection=e.target.id==='qInspect'
 const prova=e.submitter?.value!=='save'
 setPosting(true);noteQ()
 try{
  let body,summary
  if(inspection){
   const sonuc=document.querySelector('input[name="qResult"]:checked')?.value
   if(!sonuc)throw Error('Kontrol sonucu seçin.')
   if(sonuc==='kusurlu'&&($('qZone').value||$('qKind').value))throw Error('Seçtiğiniz bulguyu önce “Bulguyu ekle” ile listeye ekleyin.')
   if(sonuc==='kusurlu'&&!drafts.length)throw Error('En az bir kusur ekleyin.')
   const f=$('qFile').files[0]
   body={sira:(recordQ.arac[7]||0)+1,sicil:$('qWorker').value,
    sonuc,bulgular:drafts,prova,fotograf:f?await file64(f):null,aciklama:$('qCaption').value}
   summary=body.sira+'. kontrol · '+(sonuc==='gecti'?'Kusur yok':drafts.reduce((a,r)=>a+r.adet,0)+' kusur')
  }else{
   body={bulgu_id:+$('qFinding').value,islem:$('qAction').value.trim(),tutar:$('qCost').value,prova}
   summary=body.islem+' · '+tl(body.tutar)
  }
  if(token!==qToken)return
  if(!prova&&!window.confirm(no+' · '+summary+'\nİşlem zamanı onay anında otomatik kaydedilir.'+'\nBu işlem SQL Server’a kalıcı olarak yazılacak. Onaylıyor musunuz?'))return
  const response=await api('kalite/'+encodeURIComponent(no)+(inspection?'/kontrol':'/onarim'),'POST',body)
  if(token!==qToken)return
  if(prova){noteQ(response.mesaj);return}
  await loadQuality(encodeURIComponent(no),response.mesaj+' · '+dateStr(response.zaman))
 }catch(err){if(token===qToken)noteQ(err.message,true)}
 finally{setPosting(false)}
}
$('qInspect').onsubmit=submitQuality
$('qFix').onsubmit=submitQuality
for(const f of [$('qInspect'),$('qFix')])f.addEventListener('input',()=>noteQ())
