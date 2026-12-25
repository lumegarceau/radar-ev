// Pruebas (solo administrador): pestaña Surebets y botón "Reportar cuota".
// Los reportes se guardan en Firestore (config/errores, campo "rep"); el radar los aplica en cada pasada
// y la app los aplica al momento a todos los usuarios.
(function(){
  var VENTANA=120*60*1000;           // un reporte solo elimina la cuota si se hace dentro de estos minutos desde la publicación
  var SB={ts:null,rows:null,t:0,carg:false},REP={},CFG={min:1,x1:true,casa:"",imp:100};
  var SBURL="https://raw.githubusercontent.com/lumegarceau/radar-ev/datos/surebets.json";
  var MK={corners:"córners",cards:"tarjetas",shots:"remates",sot:"remates a puerta",fouls:"faltas",offsides:"fueras de juego",goals:"goles",goals1:"goles 1ª parte",corners1:"córners 1ª parte",cards1:"tarjetas 1ª parte",saves:"paradas",tk:"entradas",drawn:"faltas recibidas"};
  try{var c0=JSON.parse(localStorage.getItem("rev_sb")||"{}");if(c0.min>=0)CFG.min=c0.min;if(c0.x1===false)CFG.x1=false;if(c0.casa)CFG.casa=String(c0.casa);if(c0.imp>0)CFG.imp=c0.imp}catch(e){}
  function gcfg(){try{localStorage.setItem("rev_sb",JSON.stringify(CFG))}catch(e){}}
  function adm(){return !!(window.CUENTA&&CUENTA.admin)}
  function esc2(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
  function nkc(s){return String(s||"").toLowerCase().replace(/[^a-z0-9]/g,"")}
  function norm(s){return String(s).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g,"").replace(/[^a-z0-9|+_-]+/g,"_")}
  function co(x,d){return Number(x).toFixed(d).replace(".",",")}
  function rdKey(c,casa){return "rd|"+c.fixture+"|"+norm(c.suceso||"")+"|"+nkc(casa)}
  function sbKey(r,lado,casa){return "sb|"+norm(r.k)+"|"+lado+"|"+nkc(casa)}
  function db(){try{return window.firebase&&firebase.apps&&firebase.apps.length?firebase.firestore():null}catch(e){return null}}

  // ---------- estilos ----------
  var st=document.createElement("style");
  st.textContent=".sb4{background:var(--card,#fff);border:1px solid var(--line,#dde3ea);border-radius:14px;padding:12px 14px;margin:0 0 10px}.sb4 h3{margin:0;font-size:15px;line-height:1.3}.sb4 small{display:block;color:var(--mu,#6b7280);font-size:13px;margin-top:3px;line-height:1.4}"+
   ".sb4 .mg{float:right;font-size:20px;font-weight:800;color:#15803d;margin-left:8px}.sb4 .mg.x{color:#b45309}.sb4 .par{display:flex;gap:8px;margin-top:10px}.sb4 .par>div{flex:1;border:1px solid var(--line,#dde3ea);border-radius:10px;padding:8px 10px}.sb4 .par b{display:block;font-size:18px}.sb4 .ed4{display:block;width:100%;box-sizing:border-box;font-weight:700;font-size:18px;font-family:inherit;border:1px dashed var(--line,#cbd5e1);border-radius:6px;padding:2px 4px;margin:2px 0;background:transparent;color:inherit}.sb4 .par span{font-size:12px;color:var(--mu,#6b7280)}"+
   ".sb4 .gn{margin-top:8px;font-size:13px}.rp4{border:1px solid #b91c1c;color:#b91c1c;background:transparent;border-radius:8px;padding:5px 9px;font:600 12px/1 inherit;cursor:pointer;margin:6px 6px 0 0}.rp4.q{background:#b91c1c;color:#fff}.rp4[disabled]{opacity:.5}"+
   ".sbf{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:8px 0 12px}.sbf label{font-size:13px;color:var(--mu,#6b7280)}.sbf select{padding:7px;border:1px solid var(--line,#dde3ea);border-radius:8px;font:inherit;background:var(--card,#fff);color:inherit;max-width:160px}.sbf input[type=number]{width:70px;padding:7px;border:1px solid var(--line,#dde3ea);border-radius:8px;font:inherit;background:var(--card,#fff);color:inherit}"+
   ".nv4{float:right;margin-left:8px;background:#2563eb;color:#fff;font:700 11px/1 system-ui,sans-serif;padding:4px 7px;border-radius:6px;letter-spacing:.3px}.lg4{margin:8px 0 0;padding:6px 9px;border-radius:8px;background:#fef3c7;color:#92400e;font-size:12px;line-height:1.35}.rpb{margin-top:8px}.rpb summary{cursor:pointer;font-size:13px;color:#b91c1c}#tst40{position:fixed;left:12px;right:12px;bottom:90px;z-index:99999;border-radius:12px;padding:12px 14px;color:#fff;font:600 14px/1.3 system-ui,sans-serif;text-align:center;box-shadow:0 4px 18px #0004}";
  document.head.appendChild(st);
  function toast(t,mal){
    var e=document.getElementById("tst40");
    if(!e){e=document.createElement("div");e.id="tst40";document.body.appendChild(e)}
    e.style.background=mal?"#b91c1c":"#15803d";e.textContent=t;e.style.display="block";
    clearTimeout(e._t);e._t=setTimeout(function(){e.style.display="none"},4500);
  }

  // ---------- reportes ----------
  function aplicaRepRadar(){
    if(!window.S||!S.data)return;
    S.data.forEach(function(c){try{prep(c)}catch(e){}});
    S.data=S.data.filter(function(c){return c.best&&c.best.c>=1.4});
  }
  var p0=window.prep;
  if(typeof prep==="function"){
    prep=function(c){
      try{
        if(c&&c.cuotas&&c.fixture!=null){
          var base=c._cu0||(c._cu0=c.cuotas.slice());
          var f=base.filter(function(q){return !REP[rdKey(c,q.b)]});
          c.cuotas=f.length?f:[{b:"",c:0}];
        }
      }catch(e){}
      return p0(c);
    };
  }
  function cargaRep(){
    var d=db();
    if(!d)return false;
    d.collection("config").doc("errores").get().then(function(s){
      var x=s.exists?s.data():{},r=x.rep||{},n={},k;
      for(k in r)if(r[k]&&r[k].ok===true)n[k]=1;
      var cambio=Object.keys(n).length!==Object.keys(REP).length;
      REP=n;
      if(cambio){aplicaRepRadar();draw()}
    }).catch(function(){});
    return true;
  }
  var intentos=0;
  (function espera(){
    if(cargaRep()){setInterval(cargaRep,120000);return}
    if(++intentos<60)setTimeout(espera,1000);
  })();

  function publicado(url,campo){
    return fetch(url+"?"+Date.now()).then(function(r){return r.json()}).then(function(j){return Date.parse(j[campo])}).catch(function(){return NaN});
  }
  // key: clave del reporte; fuente: "radar" o "sb"
  function reportar(key,casa,desc,fuente){
    var d=db();
    if(!adm()||!d){toast("Solo el administrador puede reportar",1);return Promise.resolve()}
    var url=fuente==="sb"?SBURL:"radar-data.json",campo=fuente==="sb"?"ts":"updated_at";
    return publicado(url,campo).then(function(pub){
      var ahora=Date.now(),ok=!isNaN(pub)&&ahora-pub<=VENTANA;
      var o={};o[key]={ok:ok,t:ahora,pub:isNaN(pub)?null:pub,casa:casa,desc:desc};
      return d.collection("config").doc("errores").set({rep:o},{merge:true}).then(function(){
        if(ok){
          REP[key]=1;aplicaRepRadar();draw();
          toast("Cuota de "+casa+" eliminada");
        }else{
          var m=isNaN(pub)?"no se sabe cuándo se publicó":"han pasado "+Math.round((ahora-pub)/60000)+" min desde la publicación (máx. 120)";
          toast("Guardado, pero NO se elimina: "+m,1);
        }
      });
    }).catch(function(){toast("No se ha podido guardar el reporte",1)});
  }
  // doble toque para evitar errores
  document.addEventListener("click",function(e){
    var b=e.target.closest&&e.target.closest("[data-rp]");
    if(!b)return;
    e.preventDefault();e.stopPropagation();
    if(!b.classList.contains("q")){
      b.classList.add("q");b._o=b.textContent;b.textContent="¿Seguro? Toca otra vez";
      setTimeout(function(){b.classList.remove("q");if(b._o)b.textContent=b._o},4000);
      return;
    }
    b.disabled=true;
    reportar(b.getAttribute("data-rp"),b.getAttribute("data-ca"),b.getAttribute("data-d")||"",b.getAttribute("data-f")||"radar");
  },true);

  // ---------- botón en la ficha del radar ----------
  var kc0=window.k2cuotas;
  if(typeof kc0==="function"){
    k2cuotas=function(c){
      var h=kc0(c);
      try{
        if(adm()&&c&&c.q&&c.fixture!=null){
          h+='<details class="mo rpb"><summary>Reportar cuota (solo administrador)</summary><div>'+
            c.q.filter(function(o){return o.b}).map(function(o){
              return '<button type="button" class="rp4" data-rp="'+esc2(rdKey(c,o.b))+'" data-ca="'+esc2(o.b)+'" data-d="'+esc2(c.suceso)+'" data-f="radar">'+esc2(o.b)+' '+co(o.c,2)+' no está</button>';
            }).join("")+'</div></details>';
        }
      }catch(e){}
      return h;
    };
  }

  // ---------- pestaña Surebets ----------
  function ponTab(){
    if(typeof TABS==="undefined")return;
    var i=-1;TABS.forEach(function(t,k){if(t[0]==="surebets")i=k});
    if(i<0)TABS.push(["surebets","Surebets"]);
  }
  var cc0=window.cuentaCambio;
  window.cuentaCambio=function(){try{ponTab()}catch(e){}if(cc0)cc0();else if(window.S&&S.data&&S.data.length)draw()};
  ponTab();

  function carga(){
    if(SB.carg)return;SB.carg=true;
    fetch(SBURL+"?t="+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()}).catch(function(){return fetch("surebets.json?"+Date.now()).then(function(r){return r.json()})}).then(function(j){SB.ts=j.ts;SB.rows=j.sure||[];SB.t=Date.now()}).catch(function(){SB.rows=SB.rows||[]}).then(function(){SB.carg=false;if(S.tab==="surebets")draw()});
  }
    function mejor(r,todo){
    var best=null;
    (r.o||[]).forEach(function(a){
      if(REP[sbKey(r,"o",a[0])])return;
      (r.u||[]).forEach(function(b){
        if(REP[sbKey(r,"u",b[0])]||nkc(a[0])===nkc(b[0]))return;
        var s=1/a[1]+1/b[1],m=(1/s-1)*100;
        if(!todo&&CFG.casa&&nkc(a[0])!==CFG.casa&&nkc(b[0])!==CFG.casa)return;
        var x1=nkc(a[0])==="1xbet"||nkc(b[0])==="1xbet";
        if(x1&&(!CFG.x1||m<5))return;
        if(m<(todo?1:CFG.min))return;
        if(!best||m>best.m)best={m:m,s:s,a:a,b:b,x:x1};
      });
    });
    return best;
  }
  function vieja(q){return q.length<3||q[2]>30}
  function edad(q){return q.length>=3&&q[2]<=30?" · hace "+(q[2]<1?"menos de 1":q[2])+" min":""}
  // NUEVA = no estaba la ultima vez que se salio de la pestana (se guarda en este dispositivo)
  var BASE=null,CUR=[],CUROK=false,ENTRADA=false;
  function leeVisto(){try{var j=JSON.parse(localStorage.getItem("rev_sbvisto")||"null");if(!j||!j.ids)return null;var o={};j.ids.forEach(function(k){o[k]=1});return o}catch(e){return null}}
  function guardaVisto(){try{if(CUROK)localStorage.setItem("rev_sbvisto",JSON.stringify({t:Date.now(),ids:CUR}))}catch(e){}}
  window.addEventListener("pagehide",function(){if(ENTRADA)guardaVisto()});
  document.addEventListener("visibilitychange",function(){if(document.hidden&&ENTRADA)guardaVisto()});
  function inicio(r){var t=Date.parse(r.inicio);return isNaN(t)?0:t}
  var ED={},ORIG={};
  function fila(r,b,nueva){
    var l=r.linea,mk=MK[r.mercado]||r.mercado;
    var quien=r.tipo==="eq"?mk+" de "+esc2(r.equipo):mk+" totales del partido";
    ORIG[r.k+"|a|"+b.a[0]]=b.a[1];ORIG[r.k+"|b|"+b.b[0]]=b.b[1];
    var ka=r.k+"|a|"+b.a[0],kb=r.k+"|b|"+b.b[0],ca=ED[ka]||b.a[1],cb=ED[kb]||b.b[1],edt=!!(ED[ka]||ED[kb]);
    var S2=1/ca+1/cb,M2=(1/S2-1)*100;
    b={m:M2,s:S2,a:[b.a[0],ca].concat(b.a.slice(2)),b:[b.b[0],cb].concat(b.b.slice(2)),x:b.x};
    var T=CFG.imp,so=T*(1/b.a[1])/b.s,su=T*(1/b.b[1])/b.s,gan=T/b.s-T;
    var h='<div class="sb4">'+(nueva?'<span class="nv4">NUEVA</span>':'')+'<span class="mg'+(b.x?' x':'')+'"'+(M2<0?' style="color:#b91c1c"':'')+'>'+(M2<0?'':'+')+co(b.m,2)+' %</span><h3>'+esc2(r.partido)+'</h3>';
    h+='<small>'+esc2(r.liga)+' · '+esc2(r.hora)+' · '+quien+' · línea '+co(l,1)+(b.x?' · incluye 1XBET (poco fiable)':'')+'</small>';
    h+='<div class="par"><div><span>Más de '+co(l,1)+'</span><input class="ed4" inputmode="decimal" value="'+co(b.a[1],2)+'" data-ed="'+esc2(ka)+'" data-o="'+co(ORIG[ka],2)+'"><span>'+esc2(b.a[0])+edad(b.a)+'</span></div><div><span>Menos de '+co(l,1)+'</span><input class="ed4" inputmode="decimal" value="'+co(b.b[1],2)+'" data-ed="'+esc2(kb)+'" data-o="'+co(ORIG[kb],2)+'"><span>'+esc2(b.b[0])+edad(b.b)+'</span></div></div>';
    h+='<p class="ra-nt" style="margin:6px 0 0">'+(edt?'Cuota editada por ti. <a href="#" data-edx="'+esc2(r.k)+'">Restablecer</a>':'Toca una cuota para cambiarla y recalcular.')+'</p>';
    if(vieja(b.a)||vieja(b.b))h+='<p class="lg4">Alguna de estas cuotas lleva más de 30 minutos sin actualizarse. Compruébela antes de apostar.</p>';
    h+='<div class="gn">Con '+co(T,0)+' €: '+co(so,2)+' € a "más" y '+co(su,2)+' € a "menos" → beneficio '+co(gan,2)+' €</div>';
    if(adm())h+='<div><button type="button" class="rp4" data-f="sb" data-rp="'+esc2(sbKey(r,"o",b.a[0]))+'" data-ca="'+esc2(b.a[0])+'" data-d="'+esc2(r.partido+' · '+mk+' más de '+l)+'">'+esc2(b.a[0])+' (más) no está</button><button type="button" class="rp4" data-f="sb" data-rp="'+esc2(sbKey(r,"u",b.b[0]))+'" data-ca="'+esc2(b.b[0])+'" data-d="'+esc2(r.partido+' · '+mk+' menos de '+l)+'">'+esc2(b.b[0])+' (menos) no está</button></div>';
    return h+'</div>';
  }
  function vista(){
    var h='<h2 class="h2f">Surebets <small style="font-size:12px;color:#b45309">pruebas</small></h2>';
    if(!SB.rows){carga();return h+'<div class="empty">Cargando…</div>'}
    var ahora=Date.now(),L=[],ids=[];
    SB.rows.forEach(function(r){
      if(inicio(r)&&inicio(r)<=ahora)return;
      if(mejor(r,true))ids.push(r.k);
      var b=mejor(r);if(b)L.push([r,b,!!BASE&&!BASE[r.k]]);
    });
    CUR=ids;CUROK=true;
    L.sort(function(x,y){return (y[2]-x[2])||(y[1].m-x[1].m)});
    var nn=L.filter(function(p){return p[2]}).length;
    var CS={};
    SB.rows.forEach(function(r){(r.o||[]).concat(r.u||[]).forEach(function(q){CS[nkc(q[0])]=q[0]})});
    var ops='<option value="">Todas las casas</option>'+Object.keys(CS).sort().map(function(k){return '<option value="'+k+'"'+(CFG.casa===k?' selected':'')+'>'+esc2(CS[k])+'</option>'}).join("");
    h+='<div class="sbf"><label>Casa <select id="sbcasa">'+ops+'</select></label><label>Mínimo <input id="sbmin" type="number" min="0" step="0.5" value="'+CFG.min+'"> %</label><label>Importe <input id="sbimp" type="number" min="1" step="10" value="'+CFG.imp+'"> €</label><label><input id="sbx1" type="checkbox"'+(CFG.x1?' checked':'')+'> Mostrar surebets de 1XBET (desde el 5 %)</label></div>';
    h+='<p class="ra-nt" style="margin:0 0 10px">Actualizado a las '+esc2(String(SB.ts||"").slice(11,16))+'. 1XBET solo aparece desde el 5 %. Compruebe las dos cuotas en las casas antes de apostar: pueden haber cambiado.</p>';
    if(!L.length)return h+'<div class="empty">Ahora mismo no hay surebets con esos filtros.</div>';
    h+='<p class="ra-nt" style="margin:0 0 8px">'+L.length+' surebets'+(nn?' · '+nn+' nuevas desde su última visita':'')+'</p>';
    return h+L.slice(0,60).map(function(p){return fila(p[0],p[1],p[2])}).join("");
  }
  var d40=draw;
  draw=function(){
    if(S.tab==="surebets"){
      if(!ENTRADA){ENTRADA=true;BASE=leeVisto();CUROK=false}
      S.tab="ajustes";
      try{d40()}finally{S.tab="surebets"}
      var a=document.getElementById("app");
      if(a)a.innerHTML=vista();
      var n=document.getElementById("nav");
      if(n){nav();n.style.display="";document.body.classList.remove("sinnav")}
    }else{
      if(ENTRADA){ENTRADA=false;guardaVisto()}
      if(S.tab==="surebets")S.tab="radar";
      d40();
    }
  };
  document.addEventListener("change",function(e){
    var t=e.target;if(!t||S.tab!=="surebets")return;
    if(t.getAttribute&&t.getAttribute("data-ed")){
      var v=parseFloat(String(t.value).replace(",","."));
      if(v>1)ED[t.getAttribute("data-ed")]=v;else delete ED[t.getAttribute("data-ed")];
      draw();return;
    }
    if(t.id==="sbmin"){CFG.min=Math.max(0,parseFloat(String(t.value).replace(",","."))||0);gcfg();draw()}
    if(t.id==="sbimp"){CFG.imp=Math.max(1,parseFloat(String(t.value).replace(",","."))||100);gcfg();draw()}
    if(t.id==="sbcasa"){CFG.casa=String(t.value||"");gcfg();draw()}
    if(t.id==="sbx1"){CFG.x1=!!t.checked;gcfg();draw()}
  });
  document.addEventListener("click",function(e){
    var x=e.target.closest&&e.target.closest("[data-edx]");if(!x)return;
    e.preventDefault();var k=x.getAttribute("data-edx");
    Object.keys(ED).forEach(function(q){if(q.indexOf(k+"|")===0)delete ED[q]});draw();
  });
  setInterval(function(){if(S.tab==="surebets"&&Date.now()-SB.t>120000)carga()},30000);
})();
