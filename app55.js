// 1ª parte EN PRUEBAS (solo administrador): añade sus rachas a la pestaña Racha y una vista propia en el Radar.
// Datos: primera.json (lo genera primera.py). No se mezcla con los picks, la estadística ni la calibración.
(function(){
  var P={d:null,carg:false,t:0},V={on:false,ord:"ev",dia:"todos",sub:"ligas",max:60};
  function adm(){return !!(window.CUENTA&&window.CUENTA.admin)}
  function carga(){
    if(P.carg||(P.d&&Date.now()-P.t<300000))return;P.carg=true;
    fetch("primera.json?t="+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()}).catch(function(){return {radar:[],racha:[],resumen:[],vacio:true}})
      .then(function(j){P.d=j;P.t=Date.now();P.carg=false;if(adm()&&(S.tab==="rachas"||(S.tab==="radar"&&V.on)))draw()});
  }
  function vivos(k){var a=Date.now()/1000;return ((P.d&&P.d[k])||[]).filter(function(x){return x.ts>a})}
  window.raP1=function(k){if(!adm())return [];carga();return vivos(k)};
  window.p1On=function(v){V.on=v==="1";draw();window.scrollTo(0,0)};
  function resumen(){
    var X=window.RAX,L=(P.d.resumen||[]).filter(function(r){return r.n||r.pend});
    if(!L.length)return "";
    var N={goals1:"Goles",corners1:"Córners",cards1:"Tarjetas"};
    function sg(n){return (n>0?"+":"")+X.f2(n)}
    return '<details class="n-d"><summary><span>¿Está acertando?</span><em>Ver detalle</em></summary><table class="rs-t"><tr><th>1ª parte</th><th>Resueltos</th><th>Previsto</th><th>Real</th><th>EV+</th><th>Beneficio</th></tr>'+
      L.map(function(r){return '<tr><td>'+(r.t==="radar"?"Radar":"Racha")+' · '+(r.st?N[r.st]:"Todo")+'</td><td>'+r.n+'</td><td>'+(r.n?Math.round(100*r.prev/r.n)+"%":"—")+'</td><td>'+(r.n?Math.round(100*r.g/r.n)+"%":"—")+'</td><td>'+r.nev+'</td><td>'+(r.nev?sg(r.bev):"—")+'</td></tr>'}).join("")+
      '</table><p class="ra-nt">Beneficio: 1 unidad a cada suceso con EV positivo, con la cuota máxima detectada.</p></details>';
  }
  function vista(){
    var X=window.RAX,h='<h2>1ª parte (en pruebas)</h2>';
    carga();
    if(!P.d)return h+'<div class="empty">Cargando…</div>';
    var L=vivos("radar");
    h+='<p class="ra-nt">Solo lo ves tú. No cuenta en la estadística ni en la calibración.'+(P.d.updated_at?' Actualizado '+X.E(P.d.updated_at)+'.':'')+'</p>'+resumen();
    if(!L.length)return h+'<div class="empty">'+(P.d.vacio?'Todavía no hay datos. Aparecerán tras la próxima ejecución del radar.':'Ahora mismo no hay sucesos que cumplan las condiciones.')+'</div>';
    var ds=[];L.forEach(function(x){if(ds.indexOf(x.dia)<0)ds.push(x.dia)});ds.sort();
    if(V.dia!=="todos"&&ds.indexOf(V.dia)<0)V.dia="todos";
    h+='<div class="ra-l">Día</div>'+X.chips([["todos","Todos"]].concat(ds.map(function(d){return [d,X.diaL(d)]})),V.dia,"p1Set.bind(null,'dia')");
    h+='<div class="ra-l">Ver</div>'+X.chips([["ligas","Por ligas"],["lista","Lista"]],V.sub,"p1Set.bind(null,'sub')");
    h+='<div class="ra-l">Ordenar por</div>'+X.chips([["ev","EV"],["prob","Probabilidad"]],V.ord,"p1Set.bind(null,'ord')");
    var F=L.filter(function(x){return V.dia==="todos"||x.dia===V.dia}).sort(X.cmpOrd(V.ord));
    h+='<div class="ra-l">'+F.length+' sucesos</div>';
    if(V.sub==="ligas")return h+X.porLigas(F,V.ord);
    h+=F.slice(0,V.max).map(X.ficha).join("");
    if(F.length>V.max)h+='<button type="button" class="ra-mas" onclick="p1Set(\'max\','+(V.max+60)+')">Ver más ('+(F.length-V.max)+')</button>';
    return h;
  }
  window.p1Set=function(k,v){V[k]=v;if(k!=="max")V.max=60;draw()};
  var d0=draw;
  draw=function(){
    var r=d0.apply(this,arguments);
    try{
      if(S.tab==="radar"&&adm()&&window.RAX){
        var a=document.getElementById("app"),sel=window.RAX.chips([["0","Radar"],["1","1ª parte (en pruebas)"]],V.on?"1":"0","p1On");
        if(a){if(V.on)a.innerHTML=sel+vista();else a.insertAdjacentHTML("afterbegin",sel)}
      }
    }catch(e){}
    return r;
  };
  try{if(S.data&&S.data.length)draw()}catch(e){}
})();
