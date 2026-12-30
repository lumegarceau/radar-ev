// Bandeja de alertas: los avisos recibidos en este dispositivo (7 dias), con leidas / no leidas.
(function(){
  var KEY="bandeja",B=[],FILT="todas",INFO_ON=false;
  var INFO="Aquí quedan guardados los avisos que ha recibido este dispositivo en los últimos 7 días.\nToca un aviso para marcarlo como leído, o usa su botón para dejarlo como no leído. También puedes marcarlos todos a la vez.\nLas cuotas pueden haber cambiado desde el aviso. Es información, no una recomendación de apuesta.";
  var BELL='<svg viewBox="0 0 24 24"><path d="M6 8a6 6 0 0 1 12 0c0 7 3 8 3 8H3s3-1 3-8"/><path d="M10.3 20a1.9 1.9 0 0 0 3.4 0"/></svg>';

  function bd(){
    return new Promise(function(ok,ko){
      var r=indexedDB.open("radar-avisos",1);
      r.onupgradeneeded=function(){r.result.createObjectStore("kv")};
      r.onsuccess=function(){ok(r.result)};
      r.onerror=function(){ko(r.error)};
    });
  }
  function leer(k){
    return bd().then(function(db){return new Promise(function(ok){
      var q=db.transaction("kv").objectStore("kv").get(k);
      q.onsuccess=function(){ok(q.result)};q.onerror=function(){ok(null)};
    })}).catch(function(){return null});
  }
  function guardar(k,v){
    return bd().then(function(db){return new Promise(function(ok){
      var t=db.transaction("kv","readwrite");t.objectStore("kv").put(v,k);
      t.oncomplete=function(){ok()};t.onerror=function(){ok()};
    })}).catch(function(){});
  }
  function cargar(cb){
    leer(KEY).then(function(b){
      var corte=Date.now()-7*864e5;
      B=(b||[]).filter(function(x){return x&&x.rec>=corte}).sort(function(x,y){return (y.rec-x.rec)||(y.ev-x.ev)});
      if(cb)cb();
    });
  }
  // cambia el estado de lectura sobre lo ultimo guardado (el servicio de avisos puede haber anadido nuevos)
  function marca(mapa){
    B.forEach(function(x){if(x.k in mapa)x.leida=mapa[x.k]});
    return leer(KEY).then(function(b){
      b=b||[];
      b.forEach(function(x){if(x.k in mapa)x.leida=mapa[x.k]});
      return guardar(KEY,b);
    });
  }
  function sinLeer(){return B.filter(function(x){return !x.leida}).length}
  function coma(x,d){return Number(x).toFixed(d).replace(".",",")}
  function hace(ms){
    var m=Math.round((Date.now()-ms)/60000);
    if(m<2)return "ahora";
    if(m<60)return "hace "+m+" min";
    var h=Math.floor(m/60);
    if(h<24)return "hace "+h+" h";
    var d=Math.floor(h/24);
    return "hace "+d+(d===1?" día":" días");
  }
  function inicioDe(a){
    var m=/(\d\d)\/(\d\d)\s+(\d\d):(\d\d)/.exec(a.hora||"");
    if(!m)return null;
    var y=new Date(a.rec).getFullYear();
    var d=new Date(y,+m[2]-1,+m[1],+m[3],+m[4]);
    if(d.getTime()-a.rec<-200*864e5)d.setFullYear(y+1);
    return d.getTime();
  }
  function enRadar(a){
    var L=(window.S&&S.data)||[];
    for(var i=0;i<L.length;i++){if(String(L[i].fixture)+"|"+L[i].suceso===a.id)return L[i]}
    return null;
  }

  var CARGA=0;
  function aviso38(t){
    var d=document.createElement("div");d.className="toast38";d.textContent=t;
    document.body.appendChild(d);setTimeout(function(){if(d.parentNode)d.parentNode.removeChild(d)},6000);
  }
  // abre la ficha de la seleccion en el Radar: quita filtros, despliega pais > liga > partido y se desplaza hasta ella
  function irFicha(r){
    S.tab="radar";S.dia=r.dia;S.minEv="";S.minP="";S.minC="";
    S.open["p|"+r.pais]=1;S.open["l|"+r.pais+"|"+r.liga]=1;S.open["m|"+r.fixture]=1;
    draw();
    setTimeout(function(){
      var el=null,bs=document.querySelectorAll("button[data-k]");
      for(var i=0;i<bs.length;i++){
        if(bs[i].getAttribute("data-k")===r.k){el=bs[i].closest(".k2wrap")||bs[i];break}
      }
      if(!el){
        var pm=document.querySelector('details.pm[data-k="m|'+r.fixture+'"]');
        if(pm){el=pm;aviso38("En el Radar solo se muestra, en cada partido, la línea con la cuota más cercana a 1,83. Esta selección no es esa línea: puede salir en los Top 5.")}
        else aviso38("Esta selección no aparece ahora en el Radar.");
      }
      if(el){
        el.scrollIntoView({block:"center"});
        el.classList.add("flash38");
        setTimeout(function(){el.classList.remove("flash38")},3000);
      }
    },200);
  }
  function faltan(){
    for(var i=0;i<B.length;i++){
      var ini=inicioDe(B[i]);
      if((!ini||Date.now()<ini)&&!B[i].tipo&&!enRadar(B[i]))return true;
    }
    return false;
  }

  var st=document.createElement("style");
  st.textContent=".al8f{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:8px 0 12px}.al8f button{border:1px solid var(--line,#dde3ea);background:var(--card,#fff);color:var(--tx,#111);border-radius:999px;padding:7px 14px;font:600 13px/1 inherit;cursor:pointer}.al8f button.on{background:var(--ac,#16a34a);border-color:var(--ac,#16a34a);color:#fff}.al8f .mt{margin-left:auto}"+
    ".al8{background:var(--card,#fff);border:1px solid var(--line,#dde3ea);border-radius:14px;padding:12px 14px;margin:0 0 10px;cursor:pointer}.al8.no{border-color:var(--ac,#16a34a);box-shadow:0 0 0 1px var(--ac,#16a34a) inset}.al8 .t{display:flex;align-items:center;gap:8px}.al8 .t b{flex:1;font-size:15px;line-height:1.3}.al8 .t em{font-style:normal;font-size:12px;color:var(--mu,#6b7280);white-space:nowrap}.al8 .pt{width:9px;height:9px;border-radius:50%;background:var(--ac,#16a34a);flex:none}.al8:not(.no) .pt{background:transparent;border:1.5px solid var(--line,#cbd5e1)}.al8 small{display:block;margin-top:4px;color:var(--mu,#6b7280);font-size:13px;line-height:1.4}.al8 .cad{display:inline-block;margin-top:6px;font-size:12px;color:var(--mu,#6b7280);background:var(--bg2,#eef1f4);border-radius:6px;padding:2px 8px}.al8.cd{opacity:.65}.al8 .ac{display:flex;gap:8px;margin-top:10px}.al8 .ac button{border:1px solid var(--line,#dde3ea);background:transparent;color:var(--tx,#111);border-radius:9px;padding:7px 12px;font:600 13px/1 inherit;cursor:pointer}.al8 .ac button.p{background:var(--ac,#16a34a);border-color:var(--ac,#16a34a);color:#fff}"+
    ".flash38{outline:3px solid var(--ac,#16a34a);outline-offset:3px;border-radius:14px;transition:outline-color .4s}.toast38{position:fixed;left:16px;right:16px;bottom:96px;z-index:60;background:#111827;color:#fff;border-radius:12px;padding:12px 14px;font-size:14px;line-height:1.4;box-shadow:0 6px 20px rgba(0,0,0,.3)}"+
    ".al8e{text-align:center;color:var(--mu,#6b7280);padding:28px 12px;line-height:1.5}.al8e button{margin-top:12px;border:0;background:var(--ac,#16a34a);color:#fff;border-radius:10px;padding:10px 16px;font:600 14px/1 inherit;cursor:pointer}";
  document.head.appendChild(st);

  function tarjeta(a){
    var ini=inicioDe(a),cad=ini&&Date.now()>=ini,r=enRadar(a);
    var h='<div class="al8'+(a.leida?'':' no')+(cad?' cd':'')+'" data-k="'+esc(a.k)+'">';
    h+='<div class="t"><span class="pt"></span><b>'+(a.tipo==="at"?'Atípica':a.tipo==="err"?'Error de cuota +'+coma(a.dif,0)+' %':'+'+coma(a.ev,1)+' %')+' · '+esc(a.suceso)+'</b><em>'+hace(a.rec)+'</em></div>';
    h+='<small>'+esc(a.partido)+(a.hora?' · '+esc(a.hora):'')+'</small>';
    if(a.sb!=null)h+='<small>'+esc(a.casa)+(a.prev!=null?' · Antes +'+coma(a.prev,1)+' %':'')+'</small>';
    else if(a.tipo)h+='<small>Cuota '+coma(a.cuota,2)+(a.casa?' en '+esc(a.casa):'')+'</small>';
    else h+='<small>Cuota '+coma(a.cuota,2)+(a.casa?' en '+esc(a.casa):'')+' · Prob. '+Math.round(a.prob)+' %'+(a.prev!=null?' · Antes +'+coma(a.prev,1)+' %':'')+'</small>';
    if(cad)h+='<span class="cad">Partido empezado</span>';
    if(!cad&&a.tipo)h+='<span class="cad">'+(a.tipo==="at"?'Está en Errores › Atípicas':'Está en la pestaña Errores')+'</span>';
    else if(!cad&&!r)h+='<span class="cad">No aparece ahora en el Radar</span>';
    h+='<div class="ac">'+(r&&!cad?'<button type="button" class="p" data-a="ver">Ver en el Radar</button>':'')+'<button type="button" data-a="t">'+(a.leida?'Marcar como no leída':'Marcar como leída')+'</button></div></div>';
    return h;
  }
  function vista(){
    var n=sinLeer();
    var L=FILT==="no"?B.filter(function(x){return !x.leida}):B;
    var h='<h2 class="h2f">Alertas<button type="button" class="inf'+(INFO_ON?' on':'')+'" data-a="i" aria-label="Qué es esto: Alertas">i</button></h2>';
    if(INFO_ON)h+='<div class="infp">'+INFO.split("\n").map(function(p){return '<p>'+esc(p)+'</p>'}).join("")+'</div>';
    if(!B.length){
      return h+'<div class="al8e">Aún no has recibido alertas en este dispositivo.<br>Actívalas en Ajustes y elige qué avisos quieres recibir.<br><button type="button" data-a="aj">Ir a Ajustes</button></div>';
    }
    h+='<div class="al8f"><button type="button" class="'+(FILT==="todas"?'on':'')+'" data-a="f" data-f="todas">Todas</button><button type="button" class="'+(FILT==="no"?'on':'')+'" data-a="f" data-f="no">No leídas'+(n?' ('+n+')':'')+'</button>'+(n?'<button type="button" class="mt" data-a="todas">Marcar todas como leídas</button>':'')+'</div>';
    if(!L.length)h+='<div class="al8e">No tienes alertas sin leer.</div>';
    else h+=L.map(tarjeta).join("");
    return h;
  }

  function campana(){
    var w=document.getElementById("hico");
    if(!w)return;
    var v=w.querySelector('[data-h="alertas"]');
    if(v)v.parentNode.removeChild(v);
    var n=sinLeer(),b=document.createElement("button");
    b.type="button";b.setAttribute("data-h","alertas");b.setAttribute("aria-label","Alertas"+(n?" ("+n+" sin leer)":""));
    b.className=S.tab==="alertas"?"on":"";
    b.innerHTML=BELL+(n?"<em>"+(n>99?"99+":n)+"</em>":"");
    w.insertBefore(b,w.firstChild);
    var o=w.querySelectorAll("button[data-h]");
    for(var i=0;i<o.length;i++){
      var t=o[i].getAttribute("data-h");
      if(t!=="alertas")o[i].className=S.tab===t?"on":"";
    }
  }

  var d8=draw;
  draw=function(){
    if(S.tab==="alertas"){
      // se dibuja la cabecera y la barra como en Ajustes y despues se sustituye el contenido
      S.tab="ajustes";
      try{d8()}finally{S.tab="alertas"}
      var a=document.getElementById("app");
      if(a)a.innerHTML=vista();
    }else d8();
    campana();
    // si hay avisos que la app aun no conoce (datos antiguos), se recargan los datos una vez
    if(S.tab==="alertas"&&Date.now()-CARGA>30000&&faltan()){CARGA=Date.now();try{load()}catch(e){}}
  };

  document.addEventListener("click",function(e){
    if(S.tab!=="alertas")return;
    var app=document.getElementById("app");
    if(!app||!app.contains(e.target))return;
    var b=e.target.closest&&e.target.closest("[data-a]");
    var card=e.target.closest&&e.target.closest(".al8");
    var acc=b?b.getAttribute("data-a"):null;
    if(acc==="i"){INFO_ON=!INFO_ON;draw();return}
    if(acc==="aj"){S.tab="ajustes";draw();window.scrollTo(0,0);return}
    if(acc==="f"){FILT=b.getAttribute("data-f");draw();return}
    if(acc==="todas"){
      var m={};B.forEach(function(x){m[x.k]=true});
      marca(m).then(draw);return;
    }
    if(!card)return;
    var k=card.getAttribute("data-k"),a=B.filter(function(x){return x.k===k})[0];
    if(!a)return;
    if(acc==="t"){var m2={};m2[k]=!a.leida;marca(m2).then(draw);return}
    if(acc==="ver"){
      var m3={};m3[k]=true;
      var r=enRadar(a);
      marca(m3).then(function(){
        if(r)irFicha(r);else draw();
      });
      return;
    }
    if(!a.leida){var m4={};m4[k]=true;marca(m4).then(draw)}
  },true);

  function refresca(){
    cargar(function(){
      if(S.tab==="alertas")draw();else campana();
    });
  }
  if("serviceWorker" in navigator){
    navigator.serviceWorker.addEventListener("message",function(e){
      var t=e.data&&e.data.t;
      if(t==="bandeja")refresca();
      if(t==="abrirAlertas"){cargar(function(){S.tab="alertas";FILT="todas";draw();window.scrollTo(0,0)})}
    });
  }
  document.addEventListener("visibilitychange",function(){if(!document.hidden)refresca()});
  // al llegar desde la notificacion
  if(/[?&]alertas=1/.test(location.search)){
    S.tab="alertas";
    try{history.replaceState(null,"",location.pathname)}catch(e){}
  }
  cargar(function(){
    if(S.data&&S.data.length)draw();
  });
})();
