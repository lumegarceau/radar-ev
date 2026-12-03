// Estadística > Remates: errores de cuota de remates (no remates a puerta) con yield, CLV y "seguibilidad".
var RM={ev:0,tipo:""};
(function(){
  var CAB=["","Total","G","P","N","Pte.","Acierto","Benef.","ROI"];
  function fila(n,a){
    var res=a.g+a.p;
    return [esc(n),a.g+a.p+a.n+a.pen+a.rev,a.g,a.p,a.n,a.pen+a.rev,pct(a.g,res),bn(a.b),res?Math.round(a.b*100/res)+"%":"-"];
  }
  function calc(L,base){var s=R.base;R.base=base;var A=acc();try{L.forEach(function(r){suma(A,r)})}finally{R.base=s}return A}
  function med(a){if(!a.length)return null;a=a.slice().sort(function(x,y){return x-y});var m=a.length>>1;return a.length%2?a[m]:(a[m-1]+a[m])/2}
  function f2(x){return Number(x).toFixed(2).replace(".",",")}
  function sg(x){return (x>=0?"+":"")+Math.round(x*100)+"%"}
  window.rmE=function(v){RM.ev=Number(v);draw()};
  window.rmT=function(v){RM.tipo=v;draw()};
  window.remStats=function(){
    var h='<h2>Remates</h2><p class="upd">Errores de cuota de <b>remates</b> (los remates a puerta no entran) publicados en Errores › fuera del radar. Se cuenta 1 unidad por error a la cuota elegida. Sirve para ver si son reales y se pueden seguir antes de publicarlos.</p>';
    h+=chips(PERS,R.per,"rP");
    h+='<div class="upd">Cuota usada en el balance</div>'+chips(BASES,R.base,"rB");
    h+='<div class="upd">EV mínimo</div>'+chips([["0","Todos"],["10","10 % o más"],["25","25 % o más"],["50","50 % o más"]],String(RM.ev),"rmE");
    h+='<div class="upd">Quién</div>'+chips([["","Todos"],["jugador","Jugadores"],["equipo","Equipos"]],RM.tipo,"rmT");
    if(!ER.data){if(typeof cargaE==="function")cargaE();else{fetch("errores.json?t="+Date.now()).then(function(r){return r.json()}).catch(function(){return {sel:{}}}).then(function(j){ER.data=j;draw()})}return h+'<div class="empty">Cargando...</div>'}
    var CU=window.CUENTA;
    if(CU&&CU.ok&&!(CU.cur&&CU.cur.cargado)){CU.curCargar();return h+'<div class="empty">Cargando...</div>'}
    var all=Object.keys(ER.data.sel||{}).map(function(k){var r=ER.data.sel[k];r._k=k;return r});
    var L=all.filter(function(r){
      if(r.mercado!=="shots")return false;
      if(!(window.efPub&&efPub(r)&&pubTs(r)>=window.DESDE_MANUAL&&enPer(fmd(r))&&cuo(r)>0))return false;
      if(RM.tipo&&r.tipo!==RM.tipo)return false;
      if(RM.ev&&!((r.auto||{}).ev>=RM.ev/100))return false;
      return true;
    });
    if(!L.length)return h+'<div class="empty">Ningún error de remates con estos filtros.</div>';
    var A=calc(L,R.base),res=A.g+A.p;
    h+='<div class="sum"><div><span>Acierto</span><b>'+pct(A.g,res)+'</b></div><div><span>Beneficio</span>'+bn(A.b)+'</div><div><span>ROI</span><b>'+(res?Math.round(A.b*100/res)+"%":"-")+'</b></div></div>';
    h+='<div class="upd">'+L.length+' errores · '+A.g+' ganados · '+A.p+' perdidos · '+A.n+' nulos · '+(A.pen+A.rev)+' pendientes. Se resuelven unas 3 horas después del partido.</div>';
    // yield segun la cuota que hubieras cogido
    var Lc=L.filter(function(r){return r.cierre&&r.cierre.c});
    h+='<h3 class="h3r">¿Y si hubieras cogido otra cuota?</h3><div class="upd">Mismas apuestas con la cuota máxima, la primera que vio el radar, la última antes de corregirse y la última que se vio antes del partido (solo las que tienen dato de cierre).</div>';
    h+=tabla(CAB,[fila("Máxima",calc(L,"max")),fila("Primera",calc(L,"primera")),fila("Última",calc(L,"ultima")),fila("De cierre ("+Lc.length+")",calc(Lc,"cierre"))]);
    // seguibilidad y CLV
    var seg=0,nseg=0,clv=[],vis=[];
    L.forEach(function(r){
      vis.push(r.vistas||1);
      var c0=(r.primera||{}).c,ci=r.cierre;
      if(!c0||!ci||!ci.c)return;
      nseg++;if(ci.c>=c0*0.98)seg++;
      if(ci.ref)clv.push(c0/ci.ref-1);
    });
    h+='<h3 class="h3r">¿Son seguibles?</h3>';
    var f=[];
    f.push(["Errores que seguían a la misma cuota en la última lectura antes del partido",nseg?Math.round(100*seg/nseg)+"% ("+seg+" de "+nseg+")":"sin datos"]);
    var cm=clv.length?clv.reduce(function(a,b){return a+b},0)/clv.length:null;
    f.push(["Cuota de la primera lectura frente al cierre de las demás casas (CLV medio)",cm==null?"sin datos":sg(cm)]);
    f.push(["Errores con la cuota por encima del cierre de las demás casas",clv.length?Math.round(100*clv.filter(function(x){return x>0}).length/clv.length)+"%":"sin datos"]);
    f.push(["Pasadas del radar en las que se vio el error (mediana)",med(vis)==null?"-":String(med(vis))]);
    h+=tabla(["Medida","Valor"],f);
    h+='<div class="upd">Si el error seguía a la misma cuota casi siempre, es más fácil apostarlo. Un CLV positivo (tu cuota por encima del cierre del resto) indica ventaja real aunque este periodo haya salido peor.</div>';
    // tramos
    function grupos(fn,orden){var G={};L.forEach(function(r){var k=fn(r);if(k==null)return;suma(G[k]=G[k]||acc(),r)});return orden.filter(function(k){return G[k]}).map(function(k){return fila(k,G[k])})}
    var NE=["EV 10 % a 25 %","EV 25 % a 50 %","EV más de 50 %","EV menos de 10 %"];
    h+='<h3 class="h3r">Por EV</h3>'+tabla(CAB,grupos(function(r){var e=(r.auto||{}).ev;if(e==null)return null;return e>=.5?NE[2]:e>=.25?NE[1]:e>=.10?NE[0]:NE[3]},NE));
    var NC=["hasta 2,00","2,00 a 3,00","3,00 a 5,00","más de 5,00"];
    h+='<h3 class="h3r">Por tramo de cuota</h3>'+tabla(CAB,grupos(function(r){var c=cuo(r);return c<=2?NC[0]:c<=3?NC[1]:c<=5?NC[2]:NC[3]},NC));
    var casas={};L.forEach(function(r){var s=r[R.base]||r.primera||{};var k=(s.casas&&s.casas[0])||"—";(casas[k]=casas[k]||acc());suma(casas[k],r)});
    h+='<h3 class="h3r">Por casa que da el error</h3>'+tabla(CAB,Object.keys(casas).sort(function(a,b){var A=casas[a],B=casas[b];return (B.g+B.p+B.n+B.pen+B.rev)-(A.g+A.p+A.n+A.pen+A.rev)}).map(function(k){return fila(k,casas[k])}));
    // ultimos
    var ic={ganada:"✓ ganada",perdida:"✗ perdida",nula:"nula",pendiente:"pendiente",revisar:"a revisar"};
    var D=L.slice().sort(function(a,b){return String(b.primera.t).localeCompare(String(a.primera.t))}).slice(0,30);
    h+='<h3 class="h3r">Últimos errores de remates</h3>'+tabla(["Día","Suceso","Cuota","Cierre","EV","Resultado"],D.map(function(r){
      var ci=r.cierre&&r.cierre.c?f2(r.cierre.c):"-",ev=(r.auto||{}).ev;
      return [String(r.inicio).slice(8,10)+"/"+String(r.inicio).slice(5,7),esc(r.suceso),f2(cuo(r)),ci,ev==null?"-":sg(ev),ic[r.estado]||r.estado];
    }));
    h+='<p class="upd">Ojo: con pocos datos no se pueden sacar conclusiones, y un error de cuota no garantiza ganar dinero: las casas pueden limitar la apuesta, anularla o corregir la cuota.</p>';
    return h;
  };
})();
