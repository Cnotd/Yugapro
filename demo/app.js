const $ = id => document.getElementById(id);
const bend = $('bend'), sway = $('sway');
document.querySelector('footer').prepend(document.querySelector('.download').cloneNode(true));
const labels = Array.from(document.querySelectorAll('[data-en]'), el => [el, el.textContent]);
let en = !navigator.language.startsWith('zh'), data;
const tr = (zh,eng) => en ? eng : zh;
function language(){
  document.documentElement.lang = en ? 'en' : 'zh-CN';
  $('lang').textContent = en ? '中文' : 'English';
  labels.forEach(([el, zh]) => el.textContent = tr(zh, el.dataset.en));
  render();
}
function draw(b){
  const t=Math.tan(b*Math.PI/360);
  const x=530-144*t, y=246+132*t;
  $('knee').setAttribute('transform', 'translate('+x+' '+y+')');
  $('line').setAttribute('points','83,390 163,317 245,243 398,102 '+x+','+y+' 662,390');
  $('thigh').setAttribute('d',`M330 127 Q386 28 438 90 L${x+15} ${y-10} Q${x+25} ${y+19} ${x-12} ${y+16} L388 151 L365 165Z`);
  $('shin').setAttribute('d',`M${x-13} ${y+15} Q${x-24} ${y-15} ${x+14} ${y-12} Q${x+73} ${y+10} 667 379 L652 390 Q${x+47} ${y+50} ${x-13} ${y+15}Z`);
}
function render(){
  const b=+bend.value,s=+sway.value;
  draw(b);
  $('bv').textContent=b+'°';$('sv').textContent=s+' / 10';
  document.querySelectorAll('[data-p]').forEach(el=>el.setAttribute('aria-pressed',el.dataset.p===b+','+s));
  if(!data)return;
  const row=data[s][b], total=row[0]+row[1]+row[2];
  $('angle').textContent=row[3].toFixed(1)+'°';
  $('total').textContent=total;
  $('ring').style.setProperty('--score',total+'%');
  $('breakdown').innerHTML=tr(['准确性','稳定性','协调性'],['Accuracy','Stability','Coordination']).map((name,i)=>{
    const max=i?30:40;
    return `<div><div class="row"><span>${name}</span><b>${row[i]}/${max}</b></div><div class="meter"><i style="width:${row[i]*100/max}%"></i></div></div>`;
  }).join('');
  const ranges=[[170,180],[80,100],[160,180]];
  $('joints').innerHTML=tr(['膝关节','髋关节','肩关节'],['Knee','Hip','Shoulder']).map((name,i)=>{
    const val=row[i+3], [lo,hi]=ranges[i];
    return `<tr><td>${name}</td><td class="${val<lo||val>hi?'out':''}">${val.toFixed(1)}°</td><td>${lo}–${hi}°</td></tr>`;
  }).join('');
  $('feedback').textContent=(row[0]===40?tr('三组关节均在参考范围内。','All three joints are in range. '):row[4]<80?tr('膝、髋角度都低于参考范围。减小屈膝幅度，观察两处变化。','Knee and hip angles are low. Reduce the bend to see both change. '):tr('膝关节角度低于 170°。试试平稳伸展预设，对比膝关节角度。','Knee angle is below 170°. Compare with the Steady preset. '))+(s>5?tr('晃动较大，试试降低晃动幅度。','Reduce sway to steady the pose. '):'');
}
$('lang').onclick=()=>{en=!en;language()};
bend.oninput=sway.oninput=render;
function set(b,s){bend.value=b;sway.value=s;render()}
$('reset').onclick=()=>set(14,3);
document.querySelectorAll('[data-p]').forEach(el=>el.onclick=()=>set(...el.dataset.p.split(',')));
language();
fetch('scores.json').then(r=>r.json()).then(d=>{data=d;render()}).catch(()=>{$('feedback').textContent=tr('数据加载失败，请刷新。','Reload to fetch scoring data.')});
