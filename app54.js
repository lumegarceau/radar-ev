// Ficha de jugador y de equipo estilo StatsHub (23/12/2026): botones L10 / L20, y bajo cada barra sede (casa/avión), minutos,
// escudo del rival y fecha. Es solo una vista de los datos guardados: no cambia probabilidades ni EV.
(function(){
  var W={},CH={};
  var MES=["ene","feb","mar","abr","may","jun","jul","ago","sep","oct","nov","dic"];
  var CASA='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"><path d="M3 11l9-8 9 8v10h-6v-6H9v6H3z"/></svg>';
  var AVION='<svg viewBox="0 0 24 24" fill="currentColor"><path d="M21 16v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5z"/></svg>';
  var css=document.createElement("style");
  css.textContent=".f54h{display:flex;align-items:center;justify-content:space-between;margin-top:8px}"
   +".f54h b{font-size:12px;color:var(--tx)}"
   +".f54t{display:flex;gap:6px}.f54t button{border:1px solid var(--line,#dde3ea);background:#fff;color:var(--mu);border-radius:8px;padding:4px 12px;font:700 12px inherit;font-family:inherit;cursor:pointer}"
   +".f54t button.on{background:#059669;border-color:#059669;color:#fff}"
   +".f54s{display:flex;gap:14px;margin:8px 0 2px;font-size:11px;color:var(--mu)}.f54s b{display:block;font-size:16px;color:var(--tx)}.f54s b.g{color:#059669}"
   +".f54w{overflow-x:auto;-webkit-overflow-scrolling:touch;margin-top:8px;padding-bottom:2px}"
   +".f54c{position:relative;display:flex;min-width:100%}"
   +".f54k{flex:1 0 0;min-width:30px;display:flex;flex-direction:column;align-items:center}"
   +".f54c.v20 .f54k{min-width:0}"
   +".f54c.v20 .f54b i,.f54c.v20 .f54b u{left:9%;right:9%;border-radius:3px 3px 0 0}"
   +".f54c.v20 .f54b em{font-size:10px}.f54c.v20 .f54b em s{display:block;font-size:8px;line-height:8px;margin:0}"
   +".f54c.v20 svg{width:11px;height:11px}.f54c.v20 .m{font-size:8px;letter-spacing:-.3px}"
   +".f54c.v20 img{width:13px;height:13px}.f54c.v20 .r{font-size:7px;letter-spacing:-.3px}"
   +".f54c.v20 .d{font-size:8px;line-height:9px;text-align:center;letter-spacing:-.2px}.f54c.v20 .d s{display:block;text-decoration:none}"
   +"@media(max-width:359px){.f54c.v20 .m,.f54c.v20 .d{font-size:6.8px;letter-spacing:-.4px}}"
   +".f54b i.q{background:repeating-linear-gradient(45deg,#e2e8f0 0 3px,#f8fafc 3px 6px)}.f54b em.q{color:var(--mu)}"
   +".f54b{position:relative;width:100%;height:96px}"
   +".f54b i{position:absolute;left:14%;right:14%;bottom:0;border-radius:5px 5px 0 0;background:#cbd5e1}"
   +".f54b i.h{background:linear-gradient(#34d399,#059669)}"
   +".f54b em{position:absolute;left:0;right:0;text-align:center;font-style:normal;font-size:11px;font-weight:800;color:var(--tx);z-index:1;text-shadow:0 0 2px #fff,0 0 2px #fff,0 0 3px #fff}"
   +".f54b u{position:absolute;left:14%;right:14%;background:#5eead4;border-radius:5px 5px 0 0}"
   +".f54b em s{text-decoration:none;color:#0f766e;font-size:9px;margin-left:1px}"
   +".f54s .a b{color:#b45309}.f54n{font-size:11px;color:var(--mu);margin-top:4px}.f54n b{color:var(--tx)}"
   +".f54l{position:absolute;left:0;right:0;border-top:2px dashed #f59e0b;pointer-events:none}"
   +""
   +".f54k svg{width:14px;height:14px;color:var(--mu);margin-top:5px}"
   +".f54k .m{font-size:10px;font-weight:700;color:var(--tx);margin-top:2px}"
   +".f54k img{width:20px;height:20px;object-fit:contain;margin-top:3px}"
   +".f54k .r{font-size:9px;font-weight:700;color:var(--mu);margin-top:3px;height:20px;line-height:20px}"
   +".f54k .d{font-size:10px;color:var(--mu);margin-top:2px;white-space:nowrap}";
  document.head.appendChild(css);
  var d0=window.deHist;
  if(typeof d0==="function"){
    window.deHist=deHist=function(r){var o=d0(r);o.serie20=r.serie20;o.serieL20=r.serieL20;o.serieV20=r.serieV20;return o};
  }
  function key(c){return [c.fixture,c.pid,c.tid,c.mercado,c.linea,c.sentido].join("|")}
  function fecha(f){
    if(!f)return "";
    var p=String(f).split("-");
    return p.length<3?"":(+p[2])+" "+MES[(+p[1])-1];
  }
  function mas(a,b){return (a&&a.length>(b||[]).length)?a:(b||[])}
  // o: {s: valores (nuevo primero), det, thr, hit(v), lab, tit}
  function hace(f){
    if(!f)return null;
    var p=String(f).split("-");if(p.length<3)return null;
    var dias=Math.floor((Date.now()-new Date(+p[0],(+p[1])-1,+p[2]).getTime())/864e5);
    if(dias<0)dias=0;
    var t=dias<1?"hoy":dias===1?"ayer":dias<14?"hace "+dias+" días":dias<60?"hace "+Math.round(dias/7)+" semanas":"hace "+Math.round(dias/30)+" meses";
    return {t:t,largo:dias>30};
  }
  // o: {s: valores (nuevo primero), det, thr, hit(v), lab, tit, ss: (opcional) lo que hizo quien le sustituyo}
  function pinta(o,n){
    var s=o.s,det=o.det||[];
    n=Math.min(n,s.length);
    if(o.ss)n=Math.min(n,o.ss.length);
    var u=s.slice(0,n).reverse(),dt=det.slice(0,n).reverse(),sx=o.ss?o.ss.slice(0,n).reverse():null;
    // sin dato del suplente (null): ese partido no se cuenta en la vista del supersub
    function sd(i){return !!sx&&sx[i]==null}
    var tot=u.map(function(v,i){return v+(sx?(sx[i]||0):0)});
    var thr=o.thr,mx=Math.max.apply(null,tot.concat([thr,1]))*(sx&&u.length>10?1.42:1.2),t=thr/mx*100;
    var hits=0,hits0=0,sm=0,mm=0,nm=0,nc=0;
    u.forEach(function(v,i){
      if(!sd(i)){nc++;if(o.hit(tot[i]))hits++;if(o.hit(v))hits0++}
      sm+=v;
      var m=dt[i]&&dt[i].m;if(m){mm+=m;nm++}
    });
    var pct=nc?Math.round(100*hits/nc):0;
    var ult=dt.length?hace(dt[dt.length-1].f):null;
    var h='<div class="f54h"><b>'+(o.tit?esc(o.tit)+' · últimos ':'Últimos ')+' '+u.length+(sx?' · con el supersub':'')+'</b>';
    if((o.ss?Math.min(s.length,o.ss.length):s.length)>10)h+='<div class="f54t"><button data-n="10"'+(n<=10?' class="on"':'')+'>L10</button><button data-n="20"'+(n>10?' class="on"':'')+'>L20</button></div>';
    h+='</div><div class="f54s"><div>Línea<b>'+o.lab+'</b></div><div>Acierto<b class="g">'+(nc?hits+'/'+nc+' · '+pct+'%':'sin datos')+'</b></div><div>Media<b>'+(sm/u.length).toFixed(1).replace(".",",")+'</b></div>'+(nm?'<div>Min. medios<b>'+Math.round(mm/nm)+'</b></div>':'')+(ult?'<div'+(ult.largo?' class="a"':'')+'>Último<b>'+ult.t+'</b></div>':'')+'</div>';
    if(sx&&nc)h+='<div class="f54n">Sin el supersub se habría cumplido en <b>'+hits0+' de '+nc+'</b> partidos.</div>';
    if(sx&&nc<u.length)h+='<div class="f54n">Rayadas (?): '+(u.length-nc)+(u.length-nc===1?' partido':' partidos')+' sin dato del suplente. No se cuentan en el acierto.</div>';
    h+='<div class="f54w"><div class="f54c'+(u.length>10?' v20':'')+'">';
    u.forEach(function(v,i){
      var x=dt[i]||{},add=sx?(sx[i]||0):0,T=v+add,p=v/mx*100,pt=T/mx*100,q=sd(i),ok=!q&&o.hit(T);
      h+='<div class="f54k"><div class="f54b"><em'+(q?' class="q"':'')+' style="bottom:calc('+(pt>=t?pt:Math.max(pt,t+2))+'% + 2px)">'+(add>0?T+'<s>+'+add+'</s>':v+(q?'<s>?</s>':''))+'</em><i class="'+(q?"q":ok?"h":"")+'" style="height:'+p+'%"></i>'+(add>0?'<u style="bottom:'+p+'%;height:'+Math.max(2,pt-p)+'%"></u>':'')+'</div>';
      if(x.l!=null)h+=(x.l?CASA:AVION);
      if(x.m)h+='<span class="m">'+x.m+"'</span>";
      if(x.i)h+='<img src="'+IMG+'teams/'+x.i+'.png" alt="" title="'+esc(x.r||"")+'" onerror="this.style.visibility=\'hidden\'">';
      else if(x.r)h+='<span class="r">'+esc(String(x.r).slice(0,3).toUpperCase())+'</span>';
      var f=fecha(x.f);if(f)h+='<span class="d">'+(u.length>10?f.replace(" ","<s>")+'</s>':f)+'</span>';
      h+='</div>';
    });
    h+='<div class="f54l" style="top:calc(96px*'+(1-t/100)+')"></div></div></div>';
    return h;
  }
  function hitf(c){return c.sentido==="under"?function(v){return v<c.linea}:function(v){return v>c.linea}}
  function lab(c){return (c.sentido==="under"?"<":"+")+String(c.linea).replace(".",",")}
  // devuelve la lista de graficos de la ficha: [{id, o}] o null si no hay datos para dibujarlos
  function graficos(c,d){
    if(c.tipo==="jugador"){
      if(!(c.serieD&&c.serieD.length&&(c.serie||[]).length&&d&&d.hit))return null;
      return [{id:"J",o:{s:mas(c.serie20,c.serie),det:c.serieD,thr:c.linea-0.5,hit:d.hit,lab:c.linea+"+"}}];
    }
    if(c.tipo==="equipo"){
      if(!(c.serieD&&c.serieD.length&&(c.serie||[]).length))return null;
      return [{id:"E",o:{s:mas(c.serie20,c.serie),det:c.serieD,thr:c.linea,hit:hitf(c),lab:lab(c)}}];
    }
    if(c.tipo==="total"){
      var out=[];
      if(c.serieL&&c.serieDL&&c.serieDL.length)out.push({id:"L",o:{s:mas(c.serieL20,c.serieL),det:c.serieDL,thr:c.linea,hit:hitf(c),lab:lab(c),tit:c.local}});
      if(c.serieV&&c.serieDV&&c.serieDV.length)out.push({id:"V",o:{s:mas(c.serieV20,c.serieV),det:c.serieDV,thr:c.linea,hit:hitf(c),lab:lab(c),tit:c.visitante}});
      return out.length?out:null;
    }
    return null;
  }
  window.F54={ss:function(c,d){
    var g=graficos(c,d);
    if(!g||!c.serieS)return null;
    var o=Object.assign({},g[0].o,{ss:c.serieS}),kk=key(c)+"|S";
    CH[kk]=o;
    return '<div class="f54" data-k="'+esc(kk)+'">'+pinta(o,W[kk]||10)+'</div>';
  }};
  var b0=barras2;
  barras2=function(c,d){
    var h=b0(c,d),g;
    try{g=graficos(c,d)}catch(e){g=null}
    if(!h||!g)return h;
    var k=key(c);
    return g.map(function(z){
      var kk=k+"|"+z.id;CH[kk]=z.o;
      return '<div class="f54" data-k="'+esc(kk)+'">'+pinta(z.o,W[kk]||10)+'</div>';
    }).join("");
  };
  document.addEventListener("click",function(e){
    var b=e.target&&e.target.closest?e.target.closest(".f54t button"):null;
    if(!b)return;
    var w=b.closest(".f54"),k=w&&w.getAttribute("data-k"),o=CH[k];
    if(!o)return;
    W[k]=+b.getAttribute("data-n");
    w.innerHTML=pinta(o,W[k]);
    var sc=w.querySelector(".f54w");if(sc)sc.scrollLeft=sc.scrollWidth;
    e.stopPropagation();
  },true);
})();
