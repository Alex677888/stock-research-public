'use strict';
const el=id=>document.getElementById(id);
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pct=v=>v==null?'样本不足':(v>0?'+':'')+v.toFixed(2)+'%';
const link=(u,t)=>'<a target="_blank" rel="noopener noreferrer" href="'+esc(new URL(u).protocol==='https:'?u:'#')+'">'+esc(t)+'</a>';
let state,selected='KO';
function chart(bars){
 const c=el('candles');c.width=800;c.height=160;const p=c.getContext('2d');
 const low=Math.min(...bars.map(b=>b[3])),high=Math.max(...bars.map(b=>b[2]));
 const y=v=>150-140*(v-low)/(high-low||1),step=c.width/bars.length;
 bars.forEach(([d,o,h,l,v],i)=>{const x=(i+.5)*step;p.strokeStyle=p.fillStyle=v>=o?'#14835c':'#aa493f';p.beginPath();p.moveTo(x,y(h));p.lineTo(x,y(l));p.stroke();p.fillRect(x-step*.28,Math.min(y(o),y(v)),step*.56,Math.max(1,Math.abs(y(o)-y(v))))})
}
function stock(){
 const s=state.stocks.find(x=>x.symbol===selected),m=state.market?.[selected];
 el('tabs').innerHTML=state.stocks.map(x=>'<button data-symbol="'+esc(x.symbol)+'" aria-pressed="'+(x.symbol===selected)+'">'+esc(x.symbol)+'</button>').join('');
 el('symbol').textContent=s.symbol;el('name').textContent=s.name;el('widget').replaceChildren();el('loadchart').hidden=false;
 const material=s.filings.find(x=>x.form==='8-K' && Date.now()-Date.parse(x.date)<7*86400000);
 el('risk').textContent=material?'披露提醒 · '+material.date+' 有 8-K 重大事项申报。请核对申报原文。':'近七日已采集的披露中未见 8-K 申报。';
 if(m){const a=m.technical,[hits,total]=m.backtest;el('quote').innerHTML='<strong>$'+Number(m.bars.at(-1)[4]).toFixed(2)+'</strong> · '+esc(m.bars.at(-1)[0])+' 日线 <canvas id="candles"></canvas><p>'+['5日','21日','126日'].map((label,i)=>label+' '+pct(a.trends[i])).join(' · ')+'</p><p>五日方向回测 '+hits+'/'+total+' · '+(a.alert?'触发波动预警':'未触发波动预警')+'</p>'+link(m.license,'行情许可');chart(m.bars)}
 else el('quote').textContent='本站尚无获准再分发的日线。5／21／126 日趋势、价格异动和预测命中率暂缺。';
 el('filings').innerHTML=s.filings.map(x=>'<div class="line"><small>'+esc(x.date)+' · SEC</small><br>'+link(x.url,x.label+' · '+x.form)+'</div>').join('')||'暂未取得记录';
}
el('tabs').onclick=e=>{if(e.target.dataset.symbol){selected=e.target.dataset.symbol;stock()}};
el('loadchart').onclick=()=>{
 const symbol=state.stocks.find(x=>x.symbol===selected).tv,w=el('widget');
 w.className='tradingview-widget-container';w.innerHTML='<div class="tradingview-widget-container__widget"></div><div class="tradingview-widget-copyright">'+link('https://www.tradingview.com/symbols/'+symbol.replace(':','-')+'/','图表由 TradingView 提供')+'</div>';
 const script=document.createElement('script');script.src='https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js';script.async=true;script.textContent=JSON.stringify({width:'100%',height:390,symbol,interval:'D',timezone:'America/New_York',theme:'light',style:'1',locale:'zh_CN',allow_symbol_change:false,studies:['STD;SMA']});
 script.onerror=()=>w.prepend('图表服务暂不可达，可通过下方链接查看。');w.append(script);el('loadchart').hidden=true;
};
function report(){const r=state.reports.find(x=>x.date===el('archive').value);el('body').innerHTML=r?[...r.body,...r.macro].map(s=>'<p>'+esc(s)+'</p>').join(''):'等待当日报告'}
el('archive').onchange=report;
async function render(){
 const embedded=el('research-data');
 if(embedded){state=JSON.parse(embedded.textContent)}
 else {
  const resp=await fetch('./data/snapshot.json',{cache:'no-cache'});
  if(!resp.ok)throw Error();
  state=await resp.json();
 }
 const age=Math.max(0,Math.floor((Date.now()-Date.parse(state.updated))/60000));
 el('status').textContent='快照 '+state.updated.slice(0,16).replace('T',' ')+' UTC · '+age+' 分钟前'+(age>45?' · 更新延迟':'');
 el('metrics').innerHTML=Object.values(state.macro).map(x=>'<div><small>'+link(x.url,x.label)+'</small><strong>'+esc(x.value)+'</strong><small>'+esc(x.period)+'</small></div>').join('')+'<div><small>监控证券</small><strong>'+state.stocks.length+'</strong></div>';
 stock();el('newsfeed').innerHTML=state.news.map(n=>'<article><small>'+esc(n.date)+' · Federal Reserve</small><h3>'+link(n.url,n.zh||n.title)+'</h3><p lang="en">'+esc(n.title)+'</p><small>'+esc(n.zh?'标题情绪 · '+n.tone:'中文翻译待更新')+'</small></article>').join('');
 el('archive').innerHTML=state.reports.map(r=>'<option>'+esc(r.date)+'</option>').join('');report();
 el('health').innerHTML=Object.entries(state.sources).map(([k,v])=>'<div>'+esc(k)+' · '+esc(v.status)+' · 最近成功 '+(v.ok?new Date(v.ok*1000).toISOString().slice(0,16)+' UTC':'暂无')+'</div>').join('');
}
render().catch(()=>el('status').textContent='研究快照加载失败，请刷新重试。');
