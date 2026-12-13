// Pestaña H2H (pruebas, solo administrador): jugadores y equipos contra un rival concreto (h2h.json, lo genera h2h.py).
(function(){
  var H={d:null,carg:false,t:0};
  var MKJ={sot:"remates a puerta",shots:"remates",drawn:"faltas recibidas",fouls:"faltas cometidas",tk:"entradas",goals:"goles"};
  var MKE={corners:"córners",cards:"tarjetas",shots:"remates",sot:"remates a puerta",fouls:"faltas"};
  function adm(){return !!(window.CUENTA&&CUENTA.admin)}
  function e2(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
  function f2(x){return Number(x).toFixed(2).replace(".",",")}
  function ponTab(){
    if(typeof TABS==="undefined")return;
    var i=-1;TABS.forEach(function(t,k){if(t[0]==="h2h")i=k});
    if(adm()&&i<0)TABS.push(["h2h","H2H"]);
    if(!adm()&&i>=0)TABS.splice(i,1);
  }
  var cc0=window.cuentaCambio;
  window.cuentaCambio=function(){try{ponTab()}catch(e){}if(cc0)cc0();else if(window.S&&S.data&&S.data.length)draw()};
  ponTab();
  function carga(){
    if(H.carg)return;H.carg=true;
    fetch("h2h.json?t="+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()}).catch(function(){return {items:[]}})
      .then(function(j){H.d=j;H.t=Date.now();H.carg=false;if(S.tab==="h2h")draw()});
  }
  function suceso(x){
    var m=x.tipo==="jugador"?MKJ[x.mercado]:MKE[x.mercado];
    if(x.mercado==="goals"&&x.n===1)return "Marca gol";
    return x.n+"+ "+(m||x.mercado);
  }
  function alc(x){return x.alcance==="total"?"en total":x.alcance==="local"?"jugando como local":"jugando como visitante"}
  function fila(x){
    var pct=Math.round(100*x.aciertos/x.total);
    var pts=(x.serie||[]).map(function(s){
      var ok=s.v>=x.n;
      return '<span title="'+e2(s.f)+(s.l?" (local)":" (visitante)")+'" style="display:inline-block;min-width:22px;text-align:center;margin:2px 3px 0 0;padding:2px 4px;border-radius:6px;font-size:12px;font-weight:700;background:'+(ok?'#e3f6ea':'#eef0f3')+';color:'+(ok?'#0b7a3b':'#6b7683')+'">'+s.v+'</span>';
    }).join("");
    var u=typeof link==="function"?link(x.casa):"#";
    return '<div class="sb4"><span class="mg">'+x.aciertos+'/'+x.total+'</span>'+
      '<h3>'+e2(x.nombre)+(x.tipo==="jugador"?' <small style="display:inline;font-weight:600">'+e2(x.equipo)+'</small>':'')+'</h3>'+
      '<div style="font-weight:800;margin-top:2px">'+e2(suceso(x))+' <span style="color:var(--ac)">'+pct+' %</span></div>'+
      '<small>'+e2(x.local)+' - '+e2(x.visitante)+' · '+e2(x.hora)+' · '+e2(x.liga)+'<br>Lo ha cumplido '+x.aciertos+' de los últimos '+x.total+' partidos contra este rival, '+alc(x)+'.'+(x.duda?' · En duda: '+e2(x.duda):'')+'</small>'+
      '<div style="margin-top:6px">'+pts+'</div>'+
      '<a class="best" style="margin-top:8px" href="'+e2(u)+'" target="_blank" rel="sponsored noopener"><span>'+e2(x.casa)+'</span><span>'+f2(x.mejor)+'</span></a></div>';
  }
  function vista(){
    var h='<h2 class="h2f">H2H <small style="font-size:12px;color:#b45309">pruebas</small></h2>';
    if(!H.d){carga();return h+'<div class="empty">Cargando…</div>'}
    var ahora=Date.now()/1000,L=(H.d.items||[]).filter(function(x){return x.ts>ahora});
    h+='<p class="ra-nt" style="margin:0 0 10px">Comportamiento de jugadores y equipos contra el rival de hoy: mínimo 4 partidos y 75 % de acierto, en total o como local/visitante. Solo se muestra el escalón más alto. Muestras pequeñas: úsalo como contexto, no como señal de valor.'+(H.d.updated_at?' Actualizado '+e2(H.d.updated_at.slice(5))+'.':'')+'</p>';
    if(!L.length)return h+'<div class="empty">Ahora mismo no hay sucesos que cumplan las condiciones.</div>';
    return h+'<p class="ra-nt" style="margin:0 0 8px">'+L.length+' sucesos</p>'+L.slice(0,80).map(fila).join("");
  }
  var d0=draw;
  draw=function(){
    if(S.tab==="h2h"&&adm()){
      S.tab="ajustes";
      try{d0()}finally{S.tab="h2h"}
      var a=document.getElementById("app");
      if(a)a.innerHTML=vista();
      var n=document.getElementById("nav");
      if(n){nav();n.style.display="";document.body.classList.remove("sinnav")}
    }else{
      if(S.tab==="h2h")S.tab="radar";
      d0();
    }
  };
  setInterval(function(){if(S.tab==="h2h"&&Date.now()-H.t>300000)carga()},60000);
})();
