// Ajustes › Alertas: avisos en el móvil cuando una selección alcanza el EV que elijas.
(function(){
  var API="https://radar-push.lumegarceau.workers.dev";   // dirección del servidor de avisos (se rellena al desplegarlo)
  var INFO="Recibe un aviso en este dispositivo cuando aparezca una selección con el EV, la cuota y la probabilidad que elijas.\nSolo avisa cuando una selección alcanza o supera tu EV por primera vez.\nTambién puedes recibir los errores de cuota y las atípicas de la pestaña Errores, cada uno con su casilla.\nSe comprueba al terminar cada pasada del radar, es decir, varias veces al día, no al instante. Las cuotas pueden cambiar.\nEs información, no una recomendación de apuesta. Solo para mayores de 18 años.";
  var abierto=false;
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
      var t=db.transaction("kv","readwrite");
      if(v===null)t.objectStore("kv").delete(k);else t.objectStore("kv").put(v,k);
      t.oncomplete=function(){ok()};t.onerror=function(){ok()};
    })}).catch(function(){});
  }
  function u8(s){
    var p="=".repeat((4-s.length%4)%4),b=(s+p).replace(/-/g,"+").replace(/_/g,"/"),r=atob(b),o=new Uint8Array(r.length);
    for(var i=0;i<r.length;i++)o[i]=r.charCodeAt(i);
    return o;
  }
  function num(id,def){
    var e=document.getElementById(id),v=e?parseFloat(String(e.value).replace(",",".")):NaN;
    return isFinite(v)?v:def;
  }
  function post(ruta,cuerpo){
    return fetch(API+ruta,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(cuerpo)}).then(function(r){return r.json()});
  }
  function ios(){return /iPad|iPhone|iPod/.test(navigator.userAgent)||(navigator.platform==="MacIntel"&&navigator.maxTouchPoints>1)}
  function instalada(){return window.navigator.standalone===true||(window.matchMedia&&window.matchMedia("(display-mode: standalone)").matches)}
  function soporte(){return "serviceWorker" in navigator&&"PushManager" in window&&"Notification" in window}
  function msg(t){var e=document.getElementById("al-msg");if(e)e.textContent=t||""}
  // aviso visible en la parte baja de la pantalla (se quita solo)
  function toast(t,mal){
    var d=document.createElement("div");
    d.setAttribute("role","status");
    d.style.cssText="position:fixed;left:16px;right:16px;bottom:96px;z-index:70;text-align:center;font:600 14px/1.4 inherit;color:#fff;border-radius:12px;padding:12px 14px;box-shadow:0 6px 20px rgba(0,0,0,.3);background:"+(mal?"#b91c1c":"#15803d");
    d.textContent=t;
    document.body.appendChild(d);
    setTimeout(function(){if(d.parentNode)d.parentNode.removeChild(d)},3500);
  }
  function campos(c){
    c=c||{ev:15,c:1.4,p:0};
    function v(x){return String(x).replace(".",",")}
    return '<div class="al-f"><label>EV mínimo (%)<input id="al-ev" inputmode="decimal" value="'+v(c.ev)+'"></label>'+
      '<label>Cuota mínima<input id="al-c" inputmode="decimal" value="'+v(c.c)+'"></label>'+
      '<label>Prob. mínima (%)<input id="al-p" inputmode="decimal" value="'+v(c.p)+'"></label></div>';
  }
  // Errores de cuota y atípicas: cada una con su interruptor (y, en los errores, la diferencia mínima con el resto de casas)
  function erCampos(c){
    var er=c&&c.er!==undefined?c.er:100,at=!!(c&&c.at);   // quien no lo ha tocado ya recibía los errores desde el 100 %
    return '<div class="al-sb"><h4>Errores</h4><label class="al-ck"><input type="checkbox" id="al-eron"'+(er!==null?' checked':'')+'> Errores de cuota</label>'+
      '<div class="al-f" style="margin:8px 0"><label style="grid-column:1/4">Que una casa pague más que el resto, como mínimo (%)<input id="al-er" inputmode="decimal" value="'+String(er===null?100:er).replace(".",",")+'"></label></div>'+
      '<label class="al-ck"><input type="checkbox" id="al-aton"'+(at?' checked':'')+'> Atípicas</label>'+
      '<p class="al-m">Un 100 % es el doble que el resto. Lo mínimo es 25 %: cuanto más bajo, más avisos. El EV, la cuota y la probabilidad de arriba no se aplican a estos avisos.</p></div>';
  }
  function erLeer(){
    var on=document.getElementById("al-eron"),at=document.getElementById("al-aton");
    return {er:on&&on.checked?Math.max(25,num("al-er",100)):null,at:!!(at&&at.checked)};
  }
  // Surebets (pruebas, solo administrador): margen minimo y casas que se excluyen
  var SBX_DEF="";
  function sbAdmin(){return !!(window.CUENTA&&CUENTA.admin)}
  function sbCampos(c){
    var on=c&&c.sb!=null,min=on?c.sb:1,x=on?(c.sx||""):SBX_DEF;
    return '<div class="al-sb"><h4>Surebets <em>pruebas</em></h4><label class="al-ck"><input type="checkbox" id="al-sbon"'+(on?' checked':'')+'> Avisarme de surebets</label>'+
      '<div class="al-f2"><label>Margen mínimo (%)<input id="al-sbmin" inputmode="decimal" value="'+String(min).replace(".",",")+'"></label>'+
      '<label>Casas a excluir<input id="al-sbx" value="'+x.replace(/"/g,"")+'" placeholder="por ejemplo: 1xbet"></label></div>'+
      '<p class="al-m">Con 1XBET solo se avisa desde el 5 %. Casas separadas por comas, en minúsculas y sin espacios (por ejemplo: 1xbet,paf). Déjalo vacío para recibir de todas.</p></div>';
  }
  function sbLeer(){
    if(!sbAdmin())return {};
    var on=document.getElementById("al-sbon");
    if(!on||!on.checked)return {s:null};
    return {s:Math.max(0,num("al-sbmin",1)),x:String((document.getElementById("al-sbx")||{}).value||"").toLowerCase().replace(/[^a-z0-9,]/g,"")};
  }
  function pinta(){
    var cont=document.getElementById("al-cont");
    if(!cont)return;
    if(!API){cont.innerHTML='<p>Las alertas estarán disponibles muy pronto.</p>';return}
    if(!soporte()){
      cont.innerHTML='<p>'+(ios()&&!instalada()?'En iPhone hay que instalar primero la app: toca Compartir y «Añadir a pantalla de inicio». Después ábrela desde el icono y vuelve aquí.':'Este navegador no permite recibir avisos.')+'</p>';return;
    }
    if(ios()&&!instalada()){
      cont.innerHTML='<p>En iPhone hay que instalar primero la app: toca Compartir y «Añadir a pantalla de inicio». Después ábrela desde el icono y vuelve aquí.</p>';return;
    }
    if(Notification.permission==="denied"){
      cont.innerHTML='<p>Has bloqueado los avisos de esta web en el navegador. Actívalos en los ajustes del navegador (permisos del sitio) y vuelve aquí.</p>';return;
    }
    navigator.serviceWorker.ready.then(function(reg){return reg.pushManager.getSubscription()}).then(function(sub){
      return leer("cfg").then(function(cfg){
        var on=!!sub&&!!cfg&&Notification.permission==="granted";
        cont.innerHTML=campos(on?cfg:null)+erCampos(on?cfg:null)+(sbAdmin()?sbCampos(on?cfg:null):'')+
          '<div class="al-b">'+
          (on?'<button type="button" class="ajp" onclick="AL37.guardar()">Guardar cambios</button><button type="button" onclick="AL37.probar()">Probar</button><button type="button" onclick="AL37.quitar()">Desactivar</button>'
             :'<button type="button" class="ajp" onclick="AL37.activar()">Activar alertas</button>')+
          '</div><p id="al-msg" class="al-m">'+(on?'Alertas activadas en este dispositivo.':'')+'</p>';
      });
    }).catch(function(){cont.innerHTML='<p>No se han podido comprobar las alertas. Inténtalo de nuevo más tarde.</p>'});
  }
  window.AL37={
    activar:function(){
      var ev=num("al-ev",15),c=num("al-c",1.4),p=num("al-p",0);
      if(ev<5){msg("El EV mínimo es 5 %.");return}
      msg("Activando…");
      Notification.requestPermission().then(function(perm){
        if(perm!=="granted"){pinta();return}
        return navigator.serviceWorker.ready.then(function(reg){
          return fetch(API+"/api/vapid").then(function(r){return r.json()}).then(function(v){
            return reg.pushManager.getSubscription().then(function(s){return s?s.unsubscribe():true}).then(function(){
              return reg.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:u8(v.pub)});
            });
          }).then(function(sub){
            var q=sbLeer(),z=erLeer();return post("/api/suscribir",{endpoint:sub.endpoint,ev:ev,c:c,p:p,s:q.s,x:q.x,r:z.er,a:z.at}).then(function(r){
              if(!r.ok)throw new Error("servidor");
              return fetch(API+"/api/alertas").then(function(x){return x.json()}).catch(function(){return {alertas:[]}});
            });
          }).then(function(d){
            var visto=(d.alertas||[]).reduce(function(m,a){return Math.max(m,a.ts||0)},0);
            var q=sbLeer(),z=erLeer();return guardar("cfg",{api:API,ev:ev,c:c,p:p,er:z.er,at:z.at,sb:q.s==null?null:q.s,sx:q.x||"",visto:visto});
          }).then(function(){pinta()});
        });
      }).catch(function(){msg("No se han podido activar las alertas. Inténtalo de nuevo.")});
    },
    guardar:function(){
      var ev=num("al-ev",15),c=num("al-c",1.4),p=num("al-p",0);
      if(ev<5){msg("El EV mínimo es 5 %.");return}
      navigator.serviceWorker.ready.then(function(reg){return reg.pushManager.getSubscription()}).then(function(sub){
        if(!sub)throw new Error("sin suscripción");
        var q=sbLeer(),z=erLeer();
        return post("/api/suscribir",{endpoint:sub.endpoint,ev:ev,c:c,p:p,s:q.s,x:q.x,r:z.er,a:z.at});
      }).then(function(r){
        if(!r.ok)throw new Error("servidor");
        return leer("cfg");
      }).then(function(cfg){
        cfg=cfg||{api:API};
        cfg.ev=ev;cfg.c=c;cfg.p=p;
        var z=erLeer();cfg.er=z.er;cfg.at=z.at;
        if(sbAdmin()){var q=sbLeer();cfg.sb=q.s==null?null:q.s;cfg.sx=q.x||""}
        return guardar("cfg",cfg);
      }).then(function(){msg("Cambios guardados.");toast("✓ Cambios guardados correctamente")}).catch(function(){msg("No se han podido guardar los cambios.");toast("No se han podido guardar los cambios",1)});
    },
    quitar:function(){
      navigator.serviceWorker.ready.then(function(reg){return reg.pushManager.getSubscription()}).then(function(sub){
        if(!sub)return;
        var e=sub.endpoint;
        return sub.unsubscribe().then(function(){return post("/api/baja",{endpoint:e}).catch(function(){})});
      }).then(function(){return guardar("cfg",null)}).then(pinta).catch(function(){msg("No se han podido desactivar.")});
    },
    probar:function(){
      navigator.serviceWorker.ready.then(function(reg){
        return reg.showNotification("Radar EV · prueba",{body:"Así te llegarán las alertas.\nSolo +18. Juega con responsabilidad.",icon:"icon-192.png",badge:"icon-192.png",tag:"radar-ev-prueba",data:{url:"./"}});
      }).then(function(){msg("Notificación de prueba enviada.")}).catch(function(){msg("No se ha podido enseñar la notificación.")});
    },
    info:function(){
      abierto=!abierto;
      var h=document.querySelector("#al37 h3"),p=document.getElementById("al-info"),b=document.getElementById("al-i");
      if(p)p.parentNode.removeChild(p);
      if(b)b.className="inf"+(abierto?" on":"");
      if(abierto&&h){
        var d=document.createElement("div");d.id="al-info";d.className="infp";
        d.innerHTML=INFO.split("\n").map(function(x){return "<p>"+x+"</p>"}).join("");
        h.parentNode.insertBefore(d,h.nextSibling);
      }
    }
  };
  var st=document.createElement("style");
  st.textContent=".al-f{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;margin:6px 0 10px}.al-f label{font-size:12px;color:#64748b;display:flex;flex-direction:column;gap:4px}.al-f input{font-size:16px;padding:9px 10px;border:1px solid var(--line,#dde3ea);border-radius:10px;background:#fff;color:var(--tx,#111);width:100%;box-sizing:border-box}.al-b{display:flex;flex-wrap:wrap;gap:8px}.al-m{margin:8px 0 0;font-size:12px;color:#64748b}.al-sb{margin:12px 0 10px;padding-top:10px;border-top:1px solid var(--line,#dde3ea)}.al-sb h4{margin:0 0 6px;font-size:14px}.al-sb h4 em{font-style:normal;font-size:11px;color:#b45309;margin-left:6px}.al-ck{display:flex;gap:8px;align-items:center;font-size:14px}.al-f2{display:grid;grid-template-columns:1fr 2fr;gap:8px;margin:8px 0}.al-f2 label{font-size:12px;color:#64748b;display:flex;flex-direction:column;gap:4px}.al-f2 input{font-size:16px;padding:9px 10px;border:1px solid var(--line,#dde3ea);border-radius:10px;background:#fff;color:var(--tx,#111);width:100%;box-sizing:border-box}";
  document.head.appendChild(st);
  var d0=draw;
  draw=function(){
    var r=d0.apply(this,arguments);
    try{
      if(S.tab==="ajustes"&&!document.getElementById("al37")){
        var bl=document.querySelectorAll("#app .ajb"),ult=bl[bl.length-1];
        var html='<div class="ajb" id="al37"><h3>Alertas <button type="button" class="inf'+(abierto?" on":"")+'" id="al-i" onclick="AL37.info()" aria-label="Qué es esto: Alertas">i</button></h3><div id="al-cont"></div></div>';
        if(ult)ult.insertAdjacentHTML("beforebegin",html);else document.getElementById("app").insertAdjacentHTML("beforeend",html);
        if(abierto){abierto=!abierto;AL37.info()}
        pinta();
      }
    }catch(e){}
    return r;
  };
})();
// fin
