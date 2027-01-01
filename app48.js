// Pestaña Orsay (pruebas, solo administrador): fueras de juego de EQUIPO en LaLiga, Premier, Ligue 1 y Serie A.
// Datos: orsay.json (lo genera orsay.py). Probabilidad según lo que hace el equipo y lo que concede el rival.
(function(){
  var O={d:null,carg:false,t:0,dia:"todos",liga:"todos",sent:"todos",casa:"todas",emin:"",qmin:"",ord:"ev",max:40,sin:0};
  function adm(){return !!(window.CUENTA&&CUENTA.admin)}
  function E(s){return typeof esc==="function"?esc(s):String(s==null?"":s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
  function f2(x){return Number(x).toFixed(2).replace(".",",")}
  function pc(x){return Math.round(x*100)}
  function num(v){var n=parseFloat(String(v==null?"":v).replace(",","."));return isNaN(n)?null:n}
  function dayStr(ts){var d=new Date(ts*1000),p=function(n){return (n<10?"0":"")+n};return d.getFullYear()+"-"+p(d.getMonth()+1)+"-"+p(d.getDate())}
  function diaL(d){var X=window.RAX;try{return X.diaL(d)}catch(e){return d}}
  function chips(a,cur,k){return window.RAX.chips(a,cur,"orSet.bind(null,'"+k+"')")}
  function carga(){
    if(O.carg||(O.d&&Date.now()-O.t<300000))return;
    O.carg=true;
    fetch("orsay.json?t="+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()}).catch(function(){return {items:[],vacio:true}})
      .then(function(j){O.d=j;O.t=Date.now();O.carg=false;if(S.tab==="orsay")draw()});
  }
  window.orSet=function(k,v){O[k]=v;O.max=40;draw()};
  window.orMas=function(){O.max+=40;draw()};
  window.orNum=function(k,v){O[k]=v;O.max=40;draw()};
  var TD=null;
  window.orNumD=function(k,v){
    clearTimeout(TD);
    TD=setTimeout(function(){
      if(O[k]===v)return;O[k]=v;O.max=40;draw();
      var e=document.querySelector('input[data-ok="'+k+'"]');
      if(e){e.focus();try{e.setSelectionRange(v.length,v.length)}catch(x){}}
    },900);
  };
  function numI(k,t){return '<label>'+t+'<input type="text" inputmode="decimal" placeholder="—" data-ok="'+k+'" value="'+E(O[k])+'" onchange="orNum(\''+k+'\',this.value)" oninput="orNumD(\''+k+'\',this.value)"></label>'}
  var st=document.createElement("style");
  st.textContent=".or-c{border:1px solid var(--line,#dde3ea);border-radius:14px;padding:12px;margin:10px 0;background:var(--card,#fff)}"+
   ".or-h{display:flex;justify-content:space-between;gap:8px;color:var(--mu,#6b7280);font-size:12px}.or-t{font-weight:800;font-size:16px;margin:6px 0 2px}"+
   ".or-s{font-size:13px;color:var(--mu,#6b7280)}.or-g{display:flex;gap:6px;margin:10px 0 6px}.or-g>div{flex:1;border:1px solid var(--line,#dde3ea);border-radius:10px;padding:6px 4px;text-align:center}"+
   ".or-g span{display:block;font-size:11px;color:var(--mu,#6b7280)}.or-g b{font-size:18px}.or-g .pos{color:#15803d}.or-g .neg{color:#b91c1c}"+
   ".or-m{font-size:12px;color:var(--mu,#6b7280);margin-top:4px}.or-b{display:flex;gap:6px;margin:8px 0}.or-b>div{flex:1;border:1px solid var(--line,#dde3ea);border-radius:10px;padding:6px;text-align:center;font-size:12px}.or-b b{display:block;font-size:15px}"+
   ".or-v{width:100%;border-collapse:collapse;margin:8px 0;font-size:14px}.or-v th{font-size:11px;font-weight:600;color:var(--mu,#6b7280);text-align:center;padding:4px 2px}.or-v td{text-align:center;padding:6px 2px;border-top:1px solid var(--line,#dde3ea);vertical-align:top}.or-v th:first-child,.or-v td:first-child{text-align:left}.or-v small{display:block;font-size:11px;color:var(--mu,#6b7280)}.or-v i{font-style:normal;font-size:12px;color:var(--mu,#6b7280)}";
  document.head.appendChild(st);
  function balance(b){
    if(!b)return "";
    var h='<div class="ra-l">Resultados de las pruebas (ya jugadas)</div><div class="or-b">';
    [["todas","Todas"],["ev>=0","EV ≥ 0"],["ev>=10","EV ≥ 10 %"],["ev>=20","EV ≥ 20 %"]].forEach(function(t){
      var x=b[t[0]]||{n:0};
      h+='<div>'+t[1]+'<b'+(x.roi!=null?' style="color:'+(x.roi>=0?'#15803d':'#b91c1c')+'"':'')+'>'+(x.roi==null?'—':(x.roi>=0?'+':'')+Math.round(x.roi*100)+' %')+'</b>'+(x.n?x.aciertos+'/'+x.n:'sin datos')+'</div>';
    });
    return h+'</div>';
  }
  function vez(t){var a=String(t).split("/");return +a[1]?'<b>'+E(t)+'</b> <i>'+Math.round(100*a[0]/a[1])+'%</i>':'—'}
  function tarjeta(x){
    var ln=(x.n-0.5).toFixed(1).replace(".",","),mas=x.sentido==="over";
    var evc=x.ev>=0?"pos":"neg";
    var h='<div class="or-c"><div class="or-h"><span>'+E(x.liga)+' · '+E(x.hora)+'</span><span>'+E(x.casa)+'</span></div>';
    h+='<div class="or-t">'+E(x.equipo)+' · '+(mas?'Más':'Menos')+' de '+ln+' fueras de juego</div>';
    h+='<div class="or-s">'+E(x.local)+' – '+E(x.visitante)+' · '+(mas?x.n+' o más':(x.n-1)+' o menos')+'</div>';
    h+='<div class="or-g"><div><span>Probabilidad</span><b>'+pc(x.prob)+'%</b></div><div><span>Cuota justa</span><b>'+(x.justa?f2(x.justa):'—')+'</b></div><div><span>'+E(x.casa)+'</span><b>'+f2(x.cuota)+'</b></div><div><span>EV</span><b class="'+evc+'">'+(x.ev>=0?'+':'')+pc(x.ev)+'%</b></div></div>';
    h+='<div class="or-m">'+E(x.equipo)+' hace '+f2(x.propio)+' por partido (últ. '+(x.ult||10)+') · el rival concede '+f2(x.concede)+' · esperado '+f2(x.lam)+'</div>';
    if(x.vp&&x.vr){
      var loc=x.lado==="local",riv=loc?x.visitante:x.local,fila=function(n,q,v,s){return '<tr><td><b>'+E(n)+'</b><small>'+q+'</small></td><td>'+vez(v[0])+'</td><td>'+vez(v[1])+'<small>'+s+'</small></td></tr>'};
      h+='<table class="or-v"><tr><th>Veces que se cumple '+(mas?'+':'−')+ln+'</th><th>Últ. 20</th><th>Últ. 10 casa/fuera</th></tr>'+
        fila(x.equipo,"los que hace",x.vp,loc?"en casa":"fuera")+fila(riv,"los que le hacen",x.vr,loc?"fuera":"en casa")+'</table>';
    }
    var oc=Object.keys(x.cuotas||{}).map(function(c){return E(c)+' '+f2(x.cuotas[c])}).join(' · ');
    if(oc)h+='<div class="or-m">Cuotas: '+oc+'</div>';
    return h+'</div>';
  }
  function vista(){
    var h='<h2>Orsay <small style="font-size:12px;font-weight:600;color:var(--mu,#6b7280)">pruebas</small></h2>';
    carga();
    if(!O.d)return h+'<div class="empty">Cargando…</div>';
    var ahora=Date.now()/1000,L=(O.d.items||[]).filter(function(x){return x.ts>ahora});
    h+='<p class="ra-nt">Fueras de juego de equipo en LaLiga, Premier, Ligue 1 y Serie A, con las cuotas de '+((O.d.casas||[]).length?E(O.d.casas.join(" y ")):'todas las casas que las ofrecen (Winamax, Codere, 1XBET y las de Kambi: Paf, LeoVegas, Speedybet...)')+'. La probabilidad sale de lo que hace el equipo y lo que concede el rival (últimos '+(O.d.v===2?'20 partidos), dando más peso al rival, y se ha ajustado con miles de partidos reales':'10 partidos), corregida con unos 12.000 partidos reales')+'. Es una prueba: todas las selecciones se guardan y, cuando se juegan, se anota si salieron, para medir el ROI.'+(O.d.updated_at?' Actualizado '+E(O.d.updated_at)+'.':'')+'</p>';
    if(O.d.v===2)h+=balance(O.d.balance);
    if(!L.length)return h+'<div class="empty">'+(O.d.vacio?'Todavía no hay datos. Aparecerán tras la próxima pasada del radar con la versión nueva.':'Ahora mismo no hay cuotas de fueras de juego de equipo en estas ligas.')+'</div>';
    var dias=[],ligas=[],casas=[];
    L.forEach(function(x){var d=dayStr(x.ts);x._d=d;if(dias.indexOf(d)<0)dias.push(d);if(ligas.indexOf(x.liga)<0)ligas.push(x.liga);if(casas.indexOf(x.casa)<0)casas.push(x.casa)});
    dias.sort();
    h+='<div class="ra-l">Día</div>'+chips([["todos","Todos"]].concat(dias.map(function(d){return [d,diaL(d)]})),O.dia,"dia");
    h+='<div class="ra-l">Liga</div>'+chips([["todos","Todas"]].concat(ligas.map(function(l){return [l,l]})),O.liga,"liga");
    h+='<div class="ra-l">Apuesta</div>'+chips([["todos","Todas"],["over","Más de"],["under","Menos de"]],O.sent,"sent");
    h+='<div class="ra-l">Casa</div>'+chips([["todas","Todas"]].concat(casas.sort().map(function(c){return [c,c]})),O.casa,"casa");
    h+='<div class="rs-i">'+numI("emin","EV mínimo (%)")+numI("qmin","Cuota mínima")+'</div>';
    h+='<div class="ra-l">Ordenar por</div>'+chips([["ev","EV"],["prob","Probabilidad"],["cuota","Cuota"],["hora","Hora"]],O.ord,"ord");
    var e1=num(O.emin),q1=num(O.qmin);
    var F=L.filter(function(x){
      if(O.dia!=="todos"&&x._d!==O.dia)return false;
      if(O.liga!=="todos"&&x.liga!==O.liga)return false;
      if(O.sent!=="todos"&&x.sentido!==O.sent)return false;
      if(O.casa!=="todas"&&x.casa!==O.casa)return false;
      if(e1!=null&&x.ev*100<e1)return false;
      if(q1!=null&&x.cuota<q1)return false;
      return true;
    });
    F.sort(function(a,b){
      if(O.ord==="prob")return b.prob-a.prob;
      if(O.ord==="cuota")return b.cuota-a.cuota;
      if(O.ord==="hora")return a.ts-b.ts||b.ev-a.ev;
      return b.ev-a.ev;
    });
    h+='<div class="ra-l">'+F.length+' selecciones</div>';
    if(!F.length)return h+'<div class="empty">Ninguna con estos filtros.</div>';
    h+=F.slice(0,O.max).map(tarjeta).join("");
    if(F.length>O.max)h+='<button type="button" class="ra-mas" onclick="orMas()">Ver más ('+(F.length-O.max)+')</button>';
    return h;
  }
  // ---------- pestaña (solo administrador) ----------
  function ponTab(){
    if(typeof TABS==="undefined")return;
    var i=-1;TABS.forEach(function(t,k){if(t[0]==="orsay")i=k});
    if(adm()&&i<0)TABS.push(["orsay","Orsay"]);
    if(!adm()&&i>=0)TABS.splice(i,1);
  }
  var cc0=window.cuentaCambio;
  window.cuentaCambio=function(){try{ponTab()}catch(e){}if(cc0)cc0();else if(window.S&&S.data&&S.data.length)draw()};
  ponTab();
  var d48=draw;
  draw=function(){
    if(S.tab==="orsay"&&adm()){
      S.tab="ajustes";
      try{d48()}finally{S.tab="orsay"}
      var a=document.getElementById("app");
      if(a)a.innerHTML=vista();
      var n=document.getElementById("nav");
      if(n){nav();n.style.display="";document.body.classList.remove("sinnav")}
    }else{
      if(S.tab==="orsay")S.tab="radar";
      d48();
    }
  };
  var ICO='<svg viewBox="0 0 24 24"><path d="M3 20h18"/><path d="M6 20V9l6-5 6 5v11"/><path d="M10 20v-5h4v5"/></svg>';
  var n0=window.nav;
  if(typeof n0==="function")window.nav=nav=function(){
    n0.apply(this,arguments);
    try{var b=document.querySelector('#nav button[data-t="orsay"]');
      if(b){var o=b.querySelector("svg");if(o)o.remove();b.insertAdjacentHTML("afterbegin",ICO);}}catch(e){}
  };
  setInterval(function(){if(S.tab==="orsay"&&Date.now()-O.t>300000)carga()},60000);
})();
