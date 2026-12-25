// Supersub (22/12/2026): en la ficha de un jugador, un interruptor suma a cada partido lo que hizo quien le sustituyó
// (los datos vienen de los cambios de cada partido: serieS). Muestra otra barra en otro color y cuántos partidos
// se habrían cumplido con el supersub. Solo es una vista: no cambia la probabilidad ni el EV.
(function(){
  var SSON={},SSC={};
  var css=document.createElement("style");
  css.textContent=".ssb{display:flex;align-items:center;gap:8px;margin:8px 0 0;font-size:12px;font-weight:700;color:var(--mu);cursor:pointer;user-select:none}"
   +".ssb i{position:relative;width:34px;height:20px;border-radius:10px;background:#cbd5e1;transition:.15s;flex:none}"
   +".ssb i:after{content:'';position:absolute;top:2px;left:2px;width:16px;height:16px;border-radius:50%;background:#fff;transition:.15s}"
   +".ssb.on i{background:#14b8a6}.ssb.on i:after{left:16px}"
   +".bc u.ss{position:absolute;left:10%;right:10%;background:#5eead4;border-radius:4px 4px 0 0}"
   +".bc em s.sx{text-decoration:none;color:#0f766e;font-size:8px;margin-left:1px}"
   +".ssr{font-size:11px;color:var(--mu);margin-top:4px}.ssr b{color:var(--tx)}";
  document.head.appendChild(css);
  var d0=window.deHist;
  if(typeof d0==="function"){
    window.deHist=deHist=function(r){var o=d0(r);o.serieS=r.serieS;return o};
  }
  function key(c){return [c.fixture,c.pid,c.mercado,c.linea].join("|")}
  function da(x){
    if(!x)return "";
    return ' data-r="'+esc(x.r||"")+'" data-l="'+(x.l?1:0)+'"'+(x.m?' data-m="'+x.m+'"':"");
  }
  function hay(c){
    if(c.tipo!=="jugador"||!c.serieS)return false;
    var s=c.serieS.slice(0,20);
    return s.some(function(v){return v>0});
  }
  function barrasSS(c,d){
    var u=d.ult.slice().reverse();                       // de más antiguo a más reciente
    var s=c.serieS.slice(0,d.ult.length).reverse();
    var det=(c.serieD||[]).slice(0,10).reverse();
    var thr=c.linea-0.5,tot=u.map(function(v,i){return v+(s[i]||0)});
    var mx=Math.max.apply(null,tot.concat([thr,1]))*1.15;
    var t=Math.round(thr/mx*100);
    var h='<div class="k2f" style="margin-top:8px"><b style="color:var(--tx)">Últimos '+u.length+' partidos</b> · con el supersub</div><div class="k2b">';
    var hits=0,hits0=0,nc=0;
    u.forEach(function(v,i){
      var q=s[i]==null,x=s[i]||0,T=v+x,pb=Math.round(v/mx*100),pt=Math.round(T/mx*100),hit=!q&&T>=c.linea;   // q: sin dato del suplente, no se cuenta
      if(!q){nc++;if(hit)hits++;if(v>=c.linea)hits0++}
      var lb=hit?pt:Math.max(pt,t+4);
      h+='<div class="bc"'+da(det[i])+'><em style="bottom:calc('+(lb+(x>0?0:0))+'% + 2px)">'+(x>0?T+'<s class="sx">+'+x+'</s>':v+(q?'<s class="sx">?</s>':''))+'</em>'
        +'<i class="'+(hit?"h":"")+'" style="height:'+pb+'%"></i>'
        +(x>0?'<u class="ss" style="bottom:'+pb+'%;height:'+Math.max(2,pt-pb)+'%"></u>':"")+'</div>';
    });
    h+='<div class="thr" style="bottom:'+t+'%"><span>+'+String(c.linea).replace(".",",")+'</span></div></div>';
    h+='<div class="k2f leg">Toca una barra para ver rival, sede y minutos.</div>';
    h+='<div class="ssr">'+(nc?'Con el supersub se habría cumplido en <b>'+hits+' de '+nc+'</b> partidos (sin él, '+hits0+').':'')+(nc<u.length?' Con «?»: '+(u.length-nc)+' sin dato del suplente, no se cuentan.':'')+'</div>';
    return h;
  }
  var b0=barras2;
  function inner(c,d,on){
    var h;
    if(on){h=window.F54&&window.F54.ss?window.F54.ss(c,d):null;if(!h)h=barrasSS(c,d)}else h=b0(c,d);
    return '<div class="ssb'+(on?" on":"")+'" data-k="'+esc(key(c))+'"><i></i>Supersub: suma lo que hizo quien le sustituyó</div>'+h;
  }
  barras2=function(c,d){
    var h=b0(c,d);
    if(!h||!hay(c))return h;
    var k=key(c);SSC[k]=[c,d];
    return '<div class="ssw" data-k="'+esc(k)+'">'+inner(c,d,!!SSON[k])+'</div>';
  };
  document.addEventListener("click",function(e){
    var b=e.target&&e.target.closest?e.target.closest(".ssb"):null;
    if(!b)return;
    var k=b.getAttribute("data-k"),w=b.parentNode,z=SSC[k];
    if(!z||!w)return;
    SSON[k]=!SSON[k];
    w.innerHTML=inner(z[0],z[1],SSON[k]);
    e.stopPropagation();
  },true);
})();
