// Rachas › H2H (público): jugadores y equipos contra un rival concreto (h2h.json, lo genera h2h.py).
(function(){
  var SOLO_ADMIN=false;   // true = solo administrador
  var H={d:null,carg:false,t:0};
  RA.vista=RA.vista||"rachas";RA.hdia="todos";RA.htipo="todos";RA.hmk="todos";RA.hord="prob";RA.hemin="";
  function adm(){return !!(window.CUENTA&&CUENTA.admin)}
  function ver(){return !SOLO_ADMIN||adm()}
  function carga(){
    if(H.carg||(H.d&&Date.now()-H.t<300000))return;H.carg=true;
    fetch("h2h.json?t="+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()}).catch(function(){return {items:[],vacio:true}})
      .then(function(j){H.d=j;H.t=Date.now();H.carg=false;if(S.tab==="rachas"&&RA.vista==="h2h")draw()});
  }
  function dayStr(ts){var d=new Date(ts*1000),p=function(n){return (n<10?"0":"")+n};return d.getFullYear()+"-"+p(d.getMonth()+1)+"-"+p(d.getDate())}
  // probabilidad prudente: (aciertos+1)/(partidos+2), para no fiarse de 4/4 como si fuera 100 %
  function item(x){
    var p=(x.aciertos+1)/(x.total+2),ser=x.serie||[];
    var o=Object.assign({},x);
    o.prob=p;o.justa=1/p;o.ev=x.mejor?p*x.mejor-1:null;
    o.vals=ser.map(function(s){return s.v});
    o.hist=ser.map(function(s){return x.mas?s.g:(s.v>=x.n?1:0)});
    o.nivel="medio";o.viva=0;for(var i=o.hist.length-1;i>=0&&o.hist[i];i--)o.viva++;o.patron=null;o.frio=false;o.dia=dayStr(x.ts);
    var E=x.alcance==="local"?"Local":x.alcance==="visitante"?"Visitante":"Total";
    o.h2h=x.aciertos+"/"+x.total+" "+E;
    o.h2ht=x.alcance==="local"?"jugando como local":x.alcance==="visitante"?"jugando como visitante":"todos los partidos";
    return window.evIgual?evIgual(o):o;
  }
  function vistaH2H(h){
    var X=window.RAX;
    carga();
    if(!H.d)return h+'<div class="empty">Cargando…</div>';
    var ahora=Date.now()/1000,L=(H.d.items||[]).filter(function(x){return x.ts>ahora&&(x.mejor||x.mas)&&(!x.pruebas||adm())}).map(item);
    h+=X.chips([["ligas","Por ligas"],["buscar","Buscador"]],RA.sub==="buscar"?"buscar":"ligas","raSet.bind(null,'sub')");
    h+='<p class="ra-nt">H2H: cómo se ha comportado cada jugador o equipo contra el rival de hoy. Mínimo 4 partidos y 75 % de acierto, en total o como local/visitante; solo sale el escalón más alto. En los H2H con cuota, la probabilidad se calcula igual que en el Radar. Si no hay cuota o faltan partidos, sale una estimación prudente del H2H, sin EV.'+(H.d.updated_at?' Actualizado '+X.E(H.d.updated_at)+'.':'')+'</p>';
    if(!L.length)return h+'<div class="empty">'+(H.d.vacio?'Todavía no hay datos de H2H. Aparecerán tras la próxima ejecución del radar.':'Ahora mismo no hay sucesos que cumplan las condiciones.')+'</div>';
    var dias=[],mks={};
    L.forEach(function(x){if(dias.indexOf(x.dia)<0)dias.push(x.dia);mks[x.mercado]=1});
    dias.sort();
    var MKT=Object.assign({},X.MKE,X.MKJ);
    h+='<div class="ra-l">Día</div>'+X.chips([["todos","Todos"]].concat(dias.map(function(d){return [d,X.diaL(d)]})),RA.hdia,"raSet.bind(null,'hdia')");
    if(RA.sub==="buscar"){
      h+='<div class="ra-l">Quién</div>'+X.chips([["todos","Todos"],["jugador","Jugadores"],["equipo","Equipos"]],RA.htipo,"raSet.bind(null,'htipo')");
      h+='<div class="ra-l">Mercado</div>'+X.chips([["todos","Todos"]].concat(Object.keys(mks).sort().map(function(k){return [k,MKT[k]||k]})),RA.hmk,"raSet.bind(null,'hmk')");
    }
    h+='<div class="rs-i">'+X.numI("qmin","Cuota mínima")+X.numI("hemin","EV mínimo (%)")+'</div>'+X.lhUI(L);
    h+='<div class="ra-l">Ordenar por</div>'+X.chips([["prob","Probabilidad"],["ev","EV"],["racha","Racha"],["muestra","Partidos"]],RA.hord,"raSet.bind(null,'hord')");
    var e1=X.num(RA.hemin);
    var F=L.filter(function(x){
      if(RA.hdia!=="todos"&&x.dia!==RA.hdia)return false;
      if(RA.sub==="buscar"){
        if(RA.htipo!=="todos"&&x.tipo!==RA.htipo)return false;
        if(RA.hmk!=="todos"&&x.mercado!==RA.hmk)return false;
      }
      if(!X.qOk(x)||!X.lhOk(x))return false;
      if(e1!=null&&(x.ev==null||x.ev*100<e1))return false;
      return true;
    });
    F.sort(X.cmpOrd(RA.hord));
    h+='<div class="ra-l">'+F.length+' sucesos</div>';
    if(!F.length)return h+'<div class="empty">Ninguno con estos filtros.</div>';
    if(RA.sub!=="buscar")return h+X.porLigas(F,RA.hord).replace(/La probabilidad es una estimación del modelo[^<]*/,"En H2H las muestras son pequeñas: no es una garantía.");
    h+=F.slice(0,RA.max).map(X.ficha).join("");
    if(F.length>RA.max)h+='<button type="button" class="ra-mas" onclick="raMas()">Ver más ('+(F.length-RA.max)+')</button>';
    return h;
  }
  var r0=window.rachasHtml;
  window.rachasHtml=function(){
    if(!ver()){RA.vista="rachas";return r0()}
    var sel=window.RAX.chips([["rachas","Rachas"],["h2h","H2H"],["combo","Rachas + H2H"]],RA.vista,"raSet.bind(null,'vista')");
    if(RA.vista==="h2h")return vistaH2H('<h2>Rachas</h2>'+sel);
    return r0().replace("</h2>","</h2>"+sel);
  };
  setInterval(function(){if(S.tab==="rachas"&&RA.vista==="h2h"&&Date.now()-H.t>300000)carga()},60000);
})();
