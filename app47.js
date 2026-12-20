// Rachas › Rachas + H2H: sucesos de la pestaña Rachas que además cumplen H2H contra el rival de hoy.
(function(){
  var C={d:null,carg:false,t:0};
  RA.cdia="todos";RA.cord="prob";RA.cemin="";
  function carga(){
    if(C.carg||(C.d&&Date.now()-C.t<300000))return;C.carg=true;
    fetch("h2h.json?t="+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()}).catch(function(){return {items:[],vacio:true}})
      .then(function(j){C.d=j;C.t=Date.now();C.carg=false;if(S.tab==="rachas"&&RA.vista==="combo")draw()});
  }
  var ALC={total:"Total",local:"Local",visitante:"Visitante"};
  function clave(x){return x.fixture+"|"+(x.pid||x.tid)+"|"+x.mercado}
  // para cada suceso de Rachas, mira las series H2H del mismo jugador/equipo y mercado y cuenta cuántas veces
  // cumplió ESA misma línea contra este rival (mínimo 4 partidos y 75 %, como en la pestaña H2H)
  function combina(R,Hs){
    var M={};Hs.forEach(function(h){if(h.mas)return;(M[clave(h)]=M[clave(h)]||[]).push(h)});
    var out=[];
    R.forEach(function(x){
      var hs=M[clave(x)];if(!hs)return;
      var best=null;
      hs.forEach(function(h){
        var vals=(h.serie||[]).map(function(s){return s.v});
        if(vals.length<4)return;
        var a=vals.filter(function(v){return v>=x.n}).length,t=vals.length;
        if(a/t<0.75)return;
        if(!best||a/t>best.a/best.t||(a/t===best.a/best.t&&t>best.t))best={a:a,t:t,alc:ALC[h.alcance]||"Total",vals:vals};
      });
      if(!best)return;
      var o=Object.assign({},x);o.hh=best;o.hhp=(best.a+1)/(best.t+2);out.push(o);
    });
    return out;
  }
  function dayStr(ts){var d=new Date(ts*1000),p=function(n){return (n<10?"0":"")+n};return d.getFullYear()+"-"+p(d.getMonth()+1)+"-"+p(d.getDate())}
  function ord(o){
    return function(a,b){
      if(o==="ev"){var ea=a.ev==null?-9:a.ev,eb=b.ev==null?-9:b.ev;if(ea!==eb)return eb-ea}
      else if(o==="racha"){if((b.viva||0)!==(a.viva||0))return (b.viva||0)-(a.viva||0)}
      else if(o==="h2h"){var ra=a.hh.a/a.hh.t,rb=b.hh.a/b.hh.t;if(rb!==ra)return rb-ra;if(b.hh.t!==a.hh.t)return b.hh.t-a.hh.t}
      return b.prob-a.prob||a.ts-b.ts;
    };
  }
  function vista(h){
    var X=window.RAX;carga();
    if(!RA.data&&!RA.cargando){RA.cargando=true;fetch("rachas.json?t="+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()}).catch(function(){return {items:[],vacio:true}}).then(function(j){RA.data=j;RA.cargando=false;if(S.tab==="rachas")draw()})}
    if(!C.d||!RA.data)return h+'<div class="empty">Cargando…</div>';
    var ahora=Date.now()/1000;
    var R=(RA.data.items||[]).filter(function(x){return x.ts>ahora&&x.pid!=null||x.ts>ahora&&x.tid!=null});
    var L=combina(R,(C.d.items||[]).filter(function(x){return x.ts>ahora}));
    L.forEach(function(x){x.dia=x.dia||dayStr(x.ts)});
    h+=X.chips([["ligas","Por ligas"],["buscar","Buscador"]],RA.sub==="buscar"?"buscar":"ligas","raSet.bind(null,'sub')");
    h+='<p class="ra-nt">Rachas + H2H: sucesos con racha en sus últimos partidos que además lo han cumplido contra el rival de hoy (mínimo 4 partidos y 75 %). Ejemplo: remata 2 veces a puerta en 16 de los últimos 20 y en 4 de 5 contra este equipo. La probabilidad y el EV son los de Rachas; el H2H sirve como contexto (muestra pequeña).</p>';
    if(!L.length)return h+'<div class="empty">Ahora mismo no hay sucesos que salgan en Rachas y en H2H a la vez.</div>';
    var dias=[];L.forEach(function(x){if(dias.indexOf(x.dia)<0)dias.push(x.dia)});dias.sort();
    h+='<div class="ra-l">Día</div>'+X.chips([["todos","Todos"]].concat(dias.map(function(d){return [d,X.diaL(d)]})),RA.cdia,"raSet.bind(null,'cdia')");
    h+='<div class="rs-i">'+X.numI("qmin","Cuota mínima")+X.numI("cemin","EV mínimo (%)")+'</div>'+X.lhUI(L);
    h+='<div class="ra-l">Ordenar por</div>'+X.chips([["prob","Probabilidad"],["ev","EV"],["racha","Racha"],["h2h","H2H"]],RA.cord,"raSet.bind(null,'cord')");
    var e1=X.num(RA.cemin);
    var F=L.filter(function(x){
      if(RA.cdia!=="todos"&&x.dia!==RA.cdia)return false;
      if(!X.qOk(x)||!X.lhOk(x))return false;
      if(e1!=null&&(x.ev==null||x.ev*100<e1))return false;
      return true;
    }).sort(ord(RA.cord));
    h+='<div class="ra-l">'+F.length+' sucesos</div>';
    if(!F.length)return h+'<div class="empty">Ninguno con estos filtros.</div>';
    if(RA.sub!=="buscar")return h+X.porLigas(F,"prob");
    h+=F.slice(0,RA.max).map(X.ficha).join("");
    if(F.length>RA.max)h+='<button type="button" class="ra-mas" onclick="raMas()">Ver más ('+(F.length-RA.max)+')</button>';
    return h;
  }
  var r0=window.rachasHtml;
  window.rachasHtml=function(){
    if(RA.vista!=="combo")return r0();
    var sel=window.RAX.chips([["rachas","Rachas"],["h2h","H2H"],["combo","Rachas + H2H"]],RA.vista,"raSet.bind(null,'vista')");
    return vista('<h2>Rachas</h2>'+sel);
  };
  setInterval(function(){if(S.tab==="rachas"&&RA.vista==="combo"&&Date.now()-C.t>300000)carga()},60000);
})();
