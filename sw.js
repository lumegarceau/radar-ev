self.addEventListener("install",function(e){self.skipWaiting()});
self.addEventListener("activate",function(e){e.waitUntil(self.clients.claim())});
self.addEventListener("fetch",function(e){});

// ---------- Avisos (push) ----------
// El aviso llega vacío: aquí se pregunta al servidor qué selecciones son nuevas y se filtran con los ajustes del usuario.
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
    q.onsuccess=function(){ok(q.result)};
    q.onerror=function(){ok(null)};
  })}).catch(function(){return null});
}
function guardar(k,v){
  return bd().then(function(db){return new Promise(function(ok){
    var t=db.transaction("kv","readwrite");t.objectStore("kv").put(v,k);
    t.oncomplete=function(){ok()};t.onerror=function(){ok()};
  })}).catch(function(){});
}
function coincide(a,c){
  if(a.sb!=null){
    if(c.sb==null||a.sb<c.sb)return false;
    var x=String(c.sx||"").split(",").filter(Boolean);
    return !(a.cs||[]).some(function(k){return x.indexOf(k)>=0});
  }
  if(a.tipo==="at")return !!c.at;
  if(a.tipo==="err"&&c.er!==undefined)return c.er!==null&&a.dif>=c.er&&(a.difa==null||a.difa<c.er);
  return a.ev>=c.ev&&a.cuota>=c.c&&a.prob>=c.p&&(a.prev===null||a.prev===undefined||a.prev<c.ev);
}
function esperar(ms){return new Promise(function(ok){setTimeout(ok,ms)})}
function coma(x,d){return Number(x).toFixed(d).replace(".",",")}
function quees(a){return a.sb!=null?"Surebet +"+coma(a.sb,1)+" %":a.tipo==="at"?"Atípica":a.tipo==="err"?"Error de cuota +"+coma(a.dif,0)+" %":"EV +"+coma(a.ev,1)+" %"}
var LEGAL="Solo +18. Juega con responsabilidad.";
function mensaje(m){
  if(m.length===1){
    var a=m[0];
    if(a.sb!=null)return {title:"Surebet +"+coma(a.sb,1)+" %",body:a.suceso.replace("Surebet · ","")+"\n"+a.partido+" · "+a.hora+"\n"+a.casa+"\nCompruebe las cuotas antes de apostar.\n"+LEGAL};
    if(a.tipo)return {title:quees(a)+" · "+a.suceso.split(" · ")[0],
      body:a.partido+" · "+a.hora+"\nCuota "+coma(a.cuota,2)+(a.casa?" en "+a.casa:"")+"\n"+a.suceso.split(" · ").slice(1).join(" · ")+"\n"+LEGAL};
    return {title:"EV +"+coma(a.ev,1)+" % · "+a.suceso,
      body:a.partido+" · "+a.hora+"\nCuota "+coma(a.cuota,2)+(a.casa?" en "+a.casa:"")+" · prob. "+a.prob+" %\n"+LEGAL};
  }
  if(m.every(function(a){return a.sb!=null}))return {title:m.length+" surebets nuevas",body:m.slice(0,3).map(function(a){return "+"+coma(a.sb,1)+" % "+a.suceso.replace("Surebet · ","")}).join("\n")+(m.length>3?"\n y "+(m.length-3)+" más":"")+"\n"+LEGAL};
  if(m.some(function(a){return a.tipo}))return {title:m.length+" avisos nuevos",body:m.slice(0,3).map(function(a){return quees(a)+" · "+a.suceso.replace("Surebet · ","").split(" · ")[0]}).join("\n")+(m.length>3?"\n y "+(m.length-3)+" más":"")+"\n"+LEGAL};
  var top=m.slice().sort(function(x,y){return y.ev-x.ev}).slice(0,3);
  return {title:m.length+" selecciones nuevas con tu EV",
    body:top.map(function(a){return "+"+coma(a.ev,0)+" % "+a.suceso}).join("\n")+(m.length>3?"\n y "+(m.length-3)+" más":"")+"\n"+LEGAL};
}
function aBandeja(m){
  // guarda cada aviso recibido en la bandeja del dispositivo (7 dias) para verlos luego en la app
  return leer("bandeja").then(function(b){
    b=b||[];
    var ids={};b.forEach(function(x){ids[x.k]=1});
    var ahora=Date.now();
    m.forEach(function(a){
      var k=a.id+"|"+a.ts;
      if(!ids[k])b.push({k:k,id:a.id,ts:a.ts,rec:ahora,ev:a.ev,prev:a.prev,cuota:a.cuota,casa:a.casa,suceso:a.suceso,partido:a.partido,hora:a.hora,prob:a.prob,liga:a.liga,sb:a.sb,cs:a.cs,tipo:a.tipo,dif:a.dif,leida:false});
    });
    var corte=ahora-7*864e5;
    b=b.filter(function(x){return x.rec>=corte}).slice(-300);
    return guardar("bandeja",b);
  }).then(function(){
    return self.clients.matchAll({type:"window",includeUncontrolled:true}).then(function(l){
      l.forEach(function(c){try{c.postMessage({t:"bandeja"})}catch(e){}});
    });
  }).catch(function(){});
}
function aviso(ev){
  return leer("cfg").then(function(cfg){
    var intentos=[0,3000,8000];
    function probar(i){
      if(!cfg||!cfg.api)return Promise.resolve([]);
      return esperar(intentos[i]).then(function(){
        return fetch(cfg.api+"/api/alertas",{cache:"no-store"}).then(function(r){return r.json()}).catch(function(){return {alertas:[]}});
      }).then(function(d){
        var nuevas=(d.alertas||[]).filter(function(a){return a.ts>(cfg.visto||0)});
        var m=nuevas.filter(function(a){return coincide(a,cfg)});
        if(m.length||i>=intentos.length-1){
          var maxTs=nuevas.reduce(function(x,a){return Math.max(x,a.ts)},cfg.visto||0);
          cfg.visto=maxTs;
          return guardar("cfg",cfg).then(function(){return m});
        }
        return probar(i+1);
      });
    }
    return probar(0).then(function(m){
      var t=m.length?mensaje(m):{title:"Radar EV",body:"Hay novedades en el radar. Ábrela para verlas.\n"+LEGAL};
      return (m.length?aBandeja(m):Promise.resolve()).then(function(){
        return self.registration.showNotification(t.title,{
          body:t.body,icon:"icon-192.png",badge:"icon-192.png",tag:"radar-ev-avisos",renotify:true,data:{url:m.length?"./?alertas=1":"./"}
        });
      });
    });
  });
}
self.addEventListener("push",function(e){e.waitUntil(aviso(e))});
self.addEventListener("notificationclick",function(e){
  e.notification.close();
  var url=(e.notification.data&&e.notification.data.url)||"./";
  var alertas=url.indexOf("alertas=1")>=0;
  e.waitUntil(self.clients.matchAll({type:"window",includeUncontrolled:true}).then(function(l){
    for(var i=0;i<l.length;i++){
      if("focus" in l[i]){
        var c=l[i];
        return c.focus().then(function(){if(alertas)try{c.postMessage({t:"abrirAlertas"})}catch(x){}},function(){});
      }
    }
    return self.clients.openWindow(url);
  }));
});
