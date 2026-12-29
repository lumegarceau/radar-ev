// Pestaña Racha: rachas vivas de jugadores y equipos (rachas.json, lo genera rachas.py).
// No necesita cuotas; si el radar ya tiene cuotas para esa línea, se muestran con su EV.
var RA={sub:"ligas",res:null,carg3:false,rn:{dificil:1,medio:1,facil:1},cmin:"",cmax:"",emin:"",emax:"",rtipo:"todos",ayer:null,carg2:false,rs:"todos",data:null,cargando:false,dia:"todos",liga:"todos",hd:"",hh:"",tipo:"todos",mk:"todos",niv:{dificil:1,medio:1,facil:0},ord:"prob",cuota:0,max:60};
(function(){
  var st=document.createElement("style");
  st.textContent=[
    ".ra-f{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}",
    ".ra-f button{border:1px solid var(--line);background:#fff;color:var(--tx);border-radius:999px;padding:6px 12px;font:600 13px Inter,system-ui,sans-serif;cursor:pointer}",
    ".ra-f button.on{background:var(--ac);border-color:var(--ac);color:#fff}",
    ".ra-l{font-size:11px;color:var(--mu);text-transform:uppercase;letter-spacing:.04em;margin:10px 0 0}",
    ".ra-r{background:#fff;border:1px solid var(--line);border-radius:12px;padding:11px 12px;margin:8px 0}",
    ".ra-h{display:flex;justify-content:space-between;gap:10px;align-items:flex-start}",
    ".ra-n{font-weight:800;font-size:15px}.ra-n small{font-weight:600;color:var(--mu);font-size:12px}",
    ".ra-s{font-weight:700;font-size:14px;margin-top:2px}",
    ".ra-m{font-size:12px;color:var(--mu);margin-top:2px}",
    ".ra-b{flex:none;text-align:center;border-radius:10px;padding:5px 9px;background:#e8f7ee;color:#0b7a3b;font-weight:800;font-size:13px;line-height:1.15}",
    ".ra-b span{display:block;font-size:10px;font-weight:700;opacity:.8}",
    ".ra-d{margin-top:7px;letter-spacing:2px;font-size:15px;line-height:1}",
    ".ra-d i{font-style:normal;color:#18a957}.ra-d u{text-decoration:none;color:#c3cad2}",
    ".ra-v{font-size:11px;color:var(--mu);margin-top:3px}",
    ".ra-q{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:8px;font-size:13px}",
    ".ra-q b{font-weight:800}",
    ".ra-ev{border-radius:7px;padding:2px 7px;font-weight:800;font-size:12px}",
    ".ra-ev.p{background:#18a957;color:#fff}.ra-ev.n{background:#eef0f3;color:#6b7683}",
    ".ra-fr{margin-top:6px;font-size:12px;color:#a05a00;background:#fff4e0;border-radius:7px;padding:4px 8px}",
    ".ra-nt{font-size:12px;color:var(--mu);margin:8px 0}",
    ".ra-pt{font-size:13px;font-weight:700;margin:10px 2px 2px;color:var(--tx)}.ra-pt small{font-weight:600;color:var(--mu)}",
    ".ra-res{margin:8px 0 2px;border-radius:9px;padding:7px 10px;font-weight:800;font-size:13px}",
    ".ra-res.ok{background:#e3f6ea;color:#0b7a3b}.ra-res.ko{background:#fde8e8;color:#b42318}.ra-res.no{background:#eef0f3;color:#6b7683}",
    ".rs-g{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin:8px 0}",
    ".rs-g div{background:#fff;border:1px solid var(--line);border-radius:10px;padding:8px 4px;text-align:center}",
    ".rs-g b{display:block;font-size:17px;font-weight:800}.rs-g span{font-size:10px;color:var(--mu);text-transform:uppercase;letter-spacing:.03em}",
    ".rs-p{color:#0b7a3b}.rs-m{color:#b42318}",
    ".rs-t{width:100%;border-collapse:collapse;font-size:12px;margin:4px 0 10px;background:#fff;border:1px solid var(--line);border-radius:10px;overflow:hidden}",
    ".rs-t th{font-size:10px;text-transform:uppercase;color:var(--mu);text-align:right;padding:6px 8px;background:#f6f8fa}.rs-t th:first-child,.rs-t td:first-child{text-align:left}",
    ".rs-t td{text-align:right;padding:6px 8px;border-top:1px solid var(--line);font-weight:600}",
    ".rs-i{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0}.rs-i label{flex:1;min-width:120px;font-size:11px;color:var(--mu);text-transform:uppercase}",
    ".rs-i input{display:block;width:100%;margin-top:3px;border:1px solid var(--line);border-radius:9px;padding:8px;font:600 14px Inter,system-ui,sans-serif;background:#fff;color:var(--tx)}",
    ".rs-r{display:flex;justify-content:space-between;gap:8px;align-items:center;background:#fff;border:1px solid var(--line);border-radius:10px;padding:8px 10px;margin:6px 0;font-size:13px}",
    ".rs-r small{display:block;color:var(--mu);font-size:11px;margin-top:2px}",
    ".rs-r em{font-style:normal;font-weight:800;font-size:12px;border-radius:7px;padding:3px 8px;white-space:nowrap}",
    ".rs-r em.ok{background:#e3f6ea;color:#0b7a3b}.rs-r em.ko{background:#fde8e8;color:#b42318}.rs-r em.no{background:#eef0f3;color:#6b7683}",
    ".ra-a{color:inherit;text-decoration:underline;text-decoration-color:#18a957;text-underline-offset:3px}",
    ".ra-mas{display:block;margin:12px auto;border:1px solid var(--line);background:#fff;border-radius:999px;padding:8px 18px;font-weight:700;cursor:pointer}"
  ].join("");
  document.head.appendChild(st);
  var MKJ={sot:"remates a puerta",shots:"remates",drawn:"faltas recibidas",tk:"entradas",goals:"gol",fouls:"faltas cometidas",saves:"paradas"};
  var MKE={goals1:"goles en la 1ª parte",corners1:"córners en la 1ª parte",cards1:"tarjetas en la 1ª parte",corners:"córners",cards:"tarjetas",shots:"remates",sot:"remates a puerta",fouls:"faltas",goals:"goles",offsides:"fueras de juego",mas_corners:"Más córners que el rival",mas_fouls:"Más faltas que el rival",mas_cards:"Más tarjetas que el rival",mas_offsides:"Más fueras de juego que el rival"};
  var NIV=[["dificil","Difíciles"],["medio","Medios"],["facil","Fáciles"]];
  function E(s){return typeof esc==="function"?esc(s):String(s==null?"":s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
  function f2(x){return Number(x).toFixed(2).replace(".",",")}
  function carga(){
    if(RA.data||RA.cargando)return;
    RA.cargando=true;
    fetch("rachas.json?t="+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()}).catch(function(){return {items:[],vacio:true}})
      .then(function(j){RA.data=j;RA.cargando=false;if(S.tab==="rachas")draw()});
  }
  function mkt(x){
    if(x.txt)return x.txt;
    if(x.tipo==="jugador"){
      if(x.mercado==="goals")return x.n>1?x.n+"+ goles":"Marca gol";
      return x.n+"+ "+(MKJ[x.mercado]||x.mercado);
    }
    if(x.mas)return "Más "+(({corners:"córners",fouls:"faltas",cards:"tarjetas",offsides:"fueras de juego"})[x.mercado.slice(4)]||x.mercado.slice(4))+" que el rival"+(x.condTxt?" ("+x.condTxt+")":"");
    return x.n+"+ "+(MKE[x.mercado]||x.mercado);
  }
  function diaL(d){
    var h=new Date(),p=function(o){var t=new Date(h.getTime()+o*864e5);return t.getFullYear()+"-"+("0"+(t.getMonth()+1)).slice(-2)+"-"+("0"+t.getDate()).slice(-2)};
    if(d===p(0))return "Hoy";
    if(d===p(1))return "Mañana";
    try{var t=new Date(d+"T12:00:00").toLocaleDateString("es-ES",{weekday:"short",day:"numeric"});return t.charAt(0).toUpperCase()+t.slice(1)}catch(e){return d}
  }
  function chips(arr,cur,fn){
    return '<div class="ra-f">'+arr.map(function(a){return '<button type="button" class="'+(cur===a[0]?"on":"")+'" onclick="'+fn+'(\''+a[0]+'\')">'+E(a[1])+'</button>'}).join("")+'</div>';
  }
  window.raSet=function(k,v){RA[k]=v;RA.max=60;draw()};
  window.raNiv=function(k){RA.niv[k]=RA.niv[k]?0:1;RA.max=60;draw()};
  window.raRNiv=function(k){RA.rn[k]=RA.rn[k]?0:1;RA.max=60;draw()};
  window.raMas=function(){RA.max+=60;draw()};
  function lhOk(x){
    if(RA.liga!=="todos"&&x.liga!==RA.liga)return false;
    var hm=String(x.hora||"").slice(-5);
    if(RA.hd&&hm<RA.hd)return false;
    if(RA.hh&&hm>RA.hh)return false;
    return true;
  }
  function lhUI(L){
    var seen={},ls=[];
    L.forEach(function(x){if(x.liga&&!seen[x.liga]){seen[x.liga]=1;ls.push(x.liga)}});
    ls.sort(function(a,b){var i=LIGAS.indexOf(a),j=LIGAS.indexOf(b);return (i<0?99:i)-(j<0?99:j)||a.localeCompare(b)});
    if(RA.liga!=="todos"&&!seen[RA.liga])RA.liga="todos";
    var h='<div class="ra-l">Liga</div>'+chips([["todos","Todas"]].concat(ls.map(function(l){return [l,l]})),RA.liga,"raSet.bind(null,'liga')");
    h+='<div class="rs-i"><label>Partido desde<input type="time" value="'+E(RA.hd)+'" onchange="raSet(\'hd\',this.value)"></label><label>Partido hasta<input type="time" value="'+E(RA.hh)+'" onchange="raSet(\'hh\',this.value)"></label></div>';
    return h;
  }
  function aff(b){try{return (typeof AFF!=="undefined"&&AFF[b])||(typeof AFFN!=="undefined"&&typeof nk==="function"&&AFFN[nk(b)])||""}catch(e){return ""}}
  function lk(b,t,cl){var u=aff(b);return u?'<a'+(cl?' class="'+cl+'"':'')+' href="'+E(u)+'" target="_blank" rel="sponsored noopener">'+t+'</a>':t}
  function crs(id){try{return id&&typeof cr==="function"?cr(id):""}catch(e){return ""}}
  function ficha(x){
    var J=x.tipo==="jugador";
    var lg=x.lid?'<img class="cr" src="'+(typeof IMG!=="undefined"?IMG:"")+'leagues/'+x.lid+'.png" alt="" onerror="this.style.visibility=\'hidden\'">':'';
    var h='<div class="k2 n27"><div class="n-h"><div class="n-t">'+crs(x.hid)+'<b>'+E(x.local)+'</b><i>v</i>'+crs(x.aid)+'<b>'+E(x.visitante)+'</b></div><span class="n-hr">'+E(x.hora)+'</span></div>';
    if(J){
      var cam="";
      try{cam=camisaSvg(x,BASE_COL,x.nombre)}catch(e){}
      h+='<div class="n-p"><span class="n-av">'+cam+'</span><div><b>'+E(x.nombre)+'</b><small>'+lg+E(x.liga)+' · '+E(x.equipo||"")+(x.duda?' · en duda':'')+'</small></div></div>';
    }else{
      h+='<div class="n-s">'+lg+E(x.liga)+' · '+E(x.equipo)+'</div>';
    }
    if(x.res){
      var e=x.res.estado,v=x.res.valor;
      h+=e==="acierto"?'<div class="ra-res ok">✅ Acertada · salió '+v+'</div>':e==="fallo"?'<div class="ra-res ko">❌ Fallada · salió '+v+'</div>':'<div class="ra-res no">'+(e==="no jugó"?(((x.res||{}).motivo==="suplente")?"Salió de suplente · nula":"No jugó · nula"):e==="aplazado"?"Partido aplazado":"Pendiente de resultado")+'</div>';
    }
    var evc=x.ev!=null&&x.ev>=0?"pos":"neg";
    h+='<div class="n-big"><div class="n-a"><b>'+E(mkt(x))+'</b><i>'+Math.round(x.prob*100)+'%</i><span>'+(x.h2h&&!x.deRadar?"Probabilidad estimada (H2H)":"Probabilidad estimada")+'</span></div>';
    if(x.mejor!=null&&x.ev==null)h+='<div class="n-e"><u>Cuota</u><i>'+f2(x.justa)+'</i><span>Justa · sin EV: faltan partidos</span></div></div>';
    else if(x.mejor!=null)h+='<div class="n-e"><u>EV</u><i class="'+evc+'">'+(x.ev>=0?'+':'')+Math.round(x.ev*100)+'%</i><span>Cuota estimada '+f2(x.justa)+'</span></div></div>';
    else h+='<div class="n-e"><u>Cuota</u><i>'+f2(x.justa)+'</i><span>Justa · sin cuota aún</span></div></div>';
    h+='<div class="bar"><u style="width:'+Math.round(x.prob*100)+'%"></u></div>';
    var big=x.nivel==="dificil"?5:x.nivel==="medio"?6:8;
    var pt=x.patron;
    var rt=(x.viva>=big?x.viva+' seguidos':'')+(pt?(x.viva>=big?' · ':'')+pt:'');
    var T=[["Racha",rt||(x.viva+" seguidos")]];
    if(x.h2h)T=[["H2H",x.h2h]];
    if(x.tb)T=x.tb.slice();
    if(x.mejor!=null)T.push(["Mejor cuota",lk(x.casa,E(f2(x.mejor)+" · "+(x.casa||"")),"ra-a"),1]);
    if(!x.h2h&&!x.tb)T.push(["Dificultad",x.nivel==="dificil"?"Difícil":x.nivel==="medio"?"Media":"Fácil"]);
    h+='<div class="k2t">'+T.map(function(p){return '<div><span>'+E(p[0])+'</span><b>'+(p[2]?p[1]:E(p[1]))+'</b></div>'}).join("")+'</div>';
    if(x.hh)h+='<div class="k2t"><div><span>H2H contra este rival</span><b>'+x.hh.a+'/'+x.hh.t+' · '+E(x.hh.alc)+'</b></div></div>';
    if(x.series)x.series.forEach(function(q){
      h+='<div class="ra-v">'+E(q.t)+', últimos '+q.vals.length+':</div><div class="ra-d">'+q.hist.map(function(v){return v?'<i>●</i>':'<u>○</u>'}).join("")+'</div><div class="ra-v">'+q.vals.join(' · ')+' (más reciente a la derecha)</div>';
    });
    if(!x.series){
    h+='<div class="ra-d">'+x.hist.map(function(v){return v?'<i>●</i>':'<u>○</u>'}).join("")+'</div>';
    h+='<div class="ra-v">'+(x.h2h?'Contra este rival ('+E(x.h2ht||'')+'): ':'Últimos '+x.vals.length+': ')+x.vals.join(' · ')+' (más reciente a la derecha)</div>';
    }
    if(x.hh)h+='<div class="ra-v">Contra este rival: '+x.hh.vals.join(' · ')+' (más reciente a la derecha)</div>';
    if(x.cuotas&&x.cuotas.length>1){
      var cs=x.cuotas.slice().sort(function(a,b){return b.c-a.c});
      h+='<details class="n-d"><summary><span>Cuotas por casa</span><em>Ver detalle</em></summary><div class="ra-q">'+cs.map(function(q){return '<span>'+lk(q.b,E(q.b)+' <b>'+f2(q.c)+'</b>',"ra-a")+'</span>'}).join("")+'</div></details>';
    }
    if(x.frio)h+='<div class="ra-fr">Ojo: los 12 partidos anteriores a la racha estaban por debajo del 40 %. Puede ser una racha de suerte.</div>';
    if(x.arb&&x.arb.l&&x.arb.l.length)h+='<div class="k2f" style="margin-top:10px"><b style="color:var(--tx)">Árbitro: '+E(x.arb.nom)+'</b><br>'+x.arb.l.map(E).join('<br>')+'</div>';
    if(x.pruebas)h+='<div class="ra-fr">En pruebas: solo lo ves tú.</div>';
    return h+'<div class="n-f">Las cuotas pueden cambiar.</div></div>';
  }
  var fila=ficha;
  function resP(a){
    var g=0,p=0,n=0;
    a.forEach(function(x){var e=(x.res||{}).estado;if(e==="acierto")g++;else if(e==="fallo")p++;else if(e==="no jugó")n++});
    var t=[];
    if(g)t.push(g+" ✔");
    if(p)t.push(p+" ✘");
    if(n)t.push(n+" nula"+(n>1?"s":""));
    return t.join(" · ");
  }
  function cmpOrd(o){
    return function(a,b){
      if(o==="ev"){var ea=a.ev==null?-9:a.ev,eb=b.ev==null?-9:b.ev;if(ea!==eb)return eb-ea}
      else if(o==="racha"){if((b.viva||0)!==(a.viva||0))return (b.viva||0)-(a.viva||0)}
      else if(o==="muestra"){if((b.total||0)!==(a.total||0))return (b.total||0)-(a.total||0)}
      return b.prob-a.prob||a.ts-b.ts;
    };
  }
  function porLigas(F,ord){
    var P={};
    F.forEach(function(x){var a=(P[x.pais]=P[x.pais]||{});var b=(a[x.liga]=a[x.liga]||{});(b[x.fixture]=b[x.fixture]||[]).push(x)});
    var ps=Object.keys(P).sort(function(a,b){var i=ORDER.indexOf(a),j=ORDER.indexOf(b);return (i<0?99:i)-(j<0?99:j)||a.localeCompare(b)});
    S.keys=[];
    var h='<div class="chips"><button onclick="abre(1)">Abrir todo</button><button onclick="abre(0)">Cerrar todo</button></div>';
    ps.forEach(function(p){
      var ls=Object.keys(P[p]).sort(function(a,b){var i=LIGAS.indexOf(a),j=LIGAS.indexOf(b);return (i<0?99:i)-(j<0?99:j)});
      var n=0;
      ls.forEach(function(lg){Object.keys(P[p][lg]).forEach(function(f){n+=P[p][lg][f].length})});
      var kp="rp|"+p;S.keys.push(kp);
      h+='<details class="pa" data-k="'+E(kp)+'"'+(S.open[kp]?" open":"")+'><summary><span>'+((typeof FLAG!=="undefined"&&FLAG[p])||"🌍")+' '+E(p)+'</span><span class="ct">'+n+'</span></summary>';
      ls.forEach(function(lg){
        var kl="rl|"+p+"|"+lg;S.keys.push(kl);
        var fx=Object.keys(P[p][lg]).sort(function(a,b){return P[p][lg][a][0].ts-P[p][lg][b][0].ts||(a<b?-1:1)});
        var m=0;fx.forEach(function(f){m+=P[p][lg][f].length});
        h+='<details class="lg" data-k="'+E(kl)+'"'+(S.open[kl]?" open":"")+'><summary><span>'+E(lg)+'</span><span class="ct">'+m+'</span></summary><div class="lgb">';
        fx.forEach(function(f){
          var g=P[p][lg][f].slice().sort(cmpOrd(ord||"prob")),c0=g[0],km="rm|"+f;
          S.keys.push(km);
          h+='<details class="pm" data-k="'+E(km)+'"'+(S.open[km]?" open":"")+'><summary><div class="pt"><b>'+crs(c0.hid)+E(c0.local)+' v '+crs(c0.aid)+E(c0.visitante)+'</b><small>'+E(c0.hora)+'</small></div>'+(resP(g)?'<span class="res">'+resP(g)+'</span>':'')+'<span class="ct">'+g.length+'</span></summary><div class="pb">'+g.map(ficha).join("")+'</div></details>';
        });
        h+='</div></details>';
      });
      h+='</details>';
    });
    return h+'<p class="ra-nt">La probabilidad es una estimación del modelo con el historial de los últimos partidos; no es una garantía.</p>';
  }
  function cargaAyer(){
    if(RA.ayer||RA.carg2)return;
    RA.carg2=true;
    fetch("rachas_ayer.json?t="+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()}).catch(function(){return {items:[],vacio:true}})
      .then(function(j){RA.ayer=j;RA.carg2=false;if(S.tab==="rachas")draw()});
  }
  function ayerHtml(h0){
    cargaAyer();
    var h=h0;
    if(!RA.ayer)return h+'<div class="empty">Cargando…</div>';
    var L=RA.ayer.items||[];
    if(!L.length)return h+'<div class="empty">'+(RA.ayer.vacio?'Todavía no hay rachas de ayer guardadas. Se empiezan a guardar desde hoy y mañana ya podrás verlas corregidas.':'No había rachas guardadas de ayer.')+'</div>';
    h+='<p class="ra-nt">Rachas que se publicaron para el '+E(RA.ayer.dia)+', con lo que pasó de verdad. Actualizado '+E(RA.ayer.updated_at||"")+'.</p>';
    h+=chips([["ligas","Por ligas"],["buscar","Buscador"],["hoy","Hoy"],["ayer","Ayer"],["res","Resultados"]],RA.sub,"raSet.bind(null,'sub')");
    h+='<div class="ra-l">Resultado</div>'+chips([["todos","Todas"],["acierto","Acertadas"],["fallo","Falladas"]],RA.rs,"raSet.bind(null,'rs')");
    h+='<div class="ra-l">Dificultad</div><div class="ra-f">'+NIV.map(function(n){return '<button type="button" class="'+(RA.niv[n[0]]?'on':'')+'" onclick="raNiv(\''+n[0]+'\')">'+n[1]+'</button>'}).join("")+'</div>';
    h+='<div class="rs-i">'+numI("qmin","Cuota mínima")+'</div>'+lhUI(L);
    var F=L.filter(function(x){
      if(!RA.niv[x.nivel])return false;
      if(RA.rs!=="todos"&&(x.res||{}).estado!==RA.rs)return false;
      if(!qOk(x))return false;
      if(!lhOk(x))return false;
      return true;
    });
    h+='<div class="ra-l">'+F.length+' rachas</div>';
    if(!F.length)return h+'<div class="empty">Ninguna con estos filtros.</div>';
    return h+porLigas(F);
  }
  function cargaHoy(){
    if(RA.hoy||RA.carg4)return;
    RA.carg4=true;
    fetch("rachas_hoy.json?t="+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()}).catch(function(){return {items:[],vacio:true}})
      .then(function(j){RA.hoy=j;RA.carg4=false;if(S.tab==="rachas")draw()});
  }
  function hoyHtml(h0){
    cargaHoy();
    var h=h0;
    if(!RA.hoy)return h+'<div class="empty">Cargando…</div>';
    var L=RA.hoy.items||[];
    if(!L.length)return h+'<div class="empty">Todavía no ha empezado ningún partido con rachas hoy.</div>';
    h+='<p class="ra-nt">Rachas de los partidos de hoy que ya han empezado. Se corrigen unas 3 horas después del inicio. Actualizado '+E(RA.hoy.updated_at||"")+'.</p>';
    h+=chips([["ligas","Por ligas"],["buscar","Buscador"],["hoy","Hoy"],["ayer","Ayer"],["res","Resultados"]],RA.sub,"raSet.bind(null,'sub')");
    h+='<div class="ra-l">Resultado</div>'+chips([["todos","Todas"],["acierto","Acertadas"],["fallo","Falladas"]],RA.rs,"raSet.bind(null,'rs')");
    h+='<div class="ra-l">Dificultad</div><div class="ra-f">'+NIV.map(function(n){return '<button type="button" class="'+(RA.niv[n[0]]?'on':'')+'" onclick="raNiv(\''+n[0]+'\')">'+n[1]+'</button>'}).join("")+'</div>';
    h+='<div class="rs-i">'+numI("qmin","Cuota mínima")+'</div>'+lhUI(L);
    var F=L.filter(function(x){
      if(!RA.niv[x.nivel])return false;
      if(RA.rs!=="todos"&&(x.res||{}).estado!==RA.rs)return false;
      if(!qOk(x))return false;
      if(!lhOk(x))return false;
      return true;
    });
    h+='<div class="ra-l">'+F.length+' rachas</div>';
    if(!F.length)return h+'<div class="empty">Ninguna con estos filtros.</div>';
    return h+porLigas(F);
  }
  function num(v){v=String(v==null?"":v).replace(",",".").trim();if(v==="")return null;var n=parseFloat(v);return isNaN(n)?null:n}
  window.raNum=function(k,v){RA[k]=v;RA.max=60;draw()};
  function qOk(x){var q=num(RA.qmin);return q==null||(x.mejor!=null&&x.mejor>=q)}
  function numI(k,tit){return '<label>'+tit+'<input type="text" inputmode="decimal" placeholder="—" data-rk="'+k+'" value="'+E(RA[k])+'" onchange="raNum(\''+k+'\',this.value)" oninput="raNumD(\''+k+'\',this.value)"></label>'}
  var TND=null;
  window.raNumD=function(k,v){
    clearTimeout(TND);
    TND=setTimeout(function(){
      if(RA[k]===v)return;
      RA[k]=v;RA.max=60;draw();
      var e=document.querySelector('input[data-rk="'+k+'"]');
      if(e){e.focus();try{e.setSelectionRange(v.length,v.length)}catch(x){}}
    },900);
  };
  function cargaRes(){
    if(RA.res||RA.carg3)return;
    RA.carg3=true;
    fetch("rachas_resultados.json?t="+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()}).catch(function(){return {items:[],vacio:true}})
      .then(function(j){RA.res=j;RA.carg3=false;if(S.tab==="rachas")draw()});
  }
  function resumen(L){
    var o={n:0,a:0,v:0,b:0};
    L.forEach(function(x){
      var e=(x.res||{}).estado;
      if(e==="acierto"){o.n++;o.a++;o.b+=x.mejor-1}
      else if(e==="fallo"){o.n++;o.b-=1}
      else o.v++;
    });
    return o;
  }
  function sg(n,d){var t=n.toFixed(d).replace(".",",");return (n>0?"+":"")+t}
  function cl(n){return n>0?"rs-p":n<0?"rs-m":""}
  function tramos(L,campo,cortes,tit,fmt){
    var h='<div class="ra-l">'+tit+'</div><table class="rs-t"><tr><th>Tramo</th><th>Apuestas</th><th>Acierto</th><th>Beneficio</th><th>ROI</th></tr>';
    for(var i=0;i<cortes.length;i++){
      var lo=cortes[i],hi=i+1<cortes.length?cortes[i+1]:Infinity;
      var g=L.filter(function(x){var v=campo(x);return v>=lo&&v<hi});
      var r=resumen(g);
      var nm=hi===Infinity?fmt(lo)+" o más":fmt(lo)+" – "+fmt(hi);
      h+='<tr><td>'+nm+'</td><td>'+r.n+'</td><td>'+(r.n?Math.round(100*r.a/r.n)+"%":"—")+'</td><td class="'+cl(r.b)+'">'+(r.n?sg(r.b,2):"—")+'</td><td class="'+cl(r.b)+'">'+(r.n?sg(100*r.b/r.n,0)+"%":"—")+'</td></tr>';
    }
    return h+'</table>';
  }
  function curva(L){
    var P=L.filter(function(x){var e=(x.res||{}).estado;return e==="acierto"||e==="fallo"}).sort(function(a,b){return a.ts-b.ts});
    if(P.length<2)return "";
    var acc=0,pts=[0];
    P.forEach(function(x){acc+=x.res.estado==="acierto"?x.mejor-1:-1;pts.push(acc)});
    var mn=Math.min.apply(null,pts),mx=Math.max.apply(null,pts);if(mx===mn)mx=mn+1;
    var W=300,H=70,xy=pts.map(function(p,i){return (i/(pts.length-1)*W).toFixed(1)+","+(H-4-(p-mn)/(mx-mn)*(H-8)).toFixed(1)}).join(" ");
    var y0=(H-4-(0-mn)/(mx-mn)*(H-8)).toFixed(1);
    return '<div class="ra-l">Beneficio acumulado (unidades)</div><svg viewBox="0 0 '+W+' '+H+'" style="width:100%;height:80px;background:#fff;border:1px solid var(--line);border-radius:10px"><line x1="0" x2="'+W+'" y1="'+y0+'" y2="'+y0+'" stroke="#c3cad2" stroke-dasharray="3 3"/><polyline fill="none" stroke="'+(acc>=0?"#18a957":"#d92d20")+'" stroke-width="2" points="'+xy+'"/></svg>';
  }
  function resHtml(h0){
    cargaRes();
    var h=h0;
    if(!RA.res)return h+'<div class="empty">Cargando…</div>';
    var L=RA.res.items||[];
    h+=chips([["ligas","Por ligas"],["buscar","Buscador"],["hoy","Hoy"],["ayer","Ayer"],["res","Resultados"]],RA.sub,"raSet.bind(null,'sub')");
    h+='<p class="ra-nt">Solo se guardan las rachas con EV positivo en el momento de publicarse y se cuentan con la mejor cuota que había antes del partido. Beneficio en unidades: 1 unidad apostada a cada una (acertada = cuota − 1, fallada = −1; si el jugador no juega o se aplaza, se anula). Actualizado '+E(RA.res.updated_at||"—")+'.</p>';
    if(!L.length)return h+'<div class="empty">'+(RA.res.vacio?'Todavía no hay resultados guardados. Se empiezan a guardar con las rachas que ya han jugado y tienen EV positivo; empezarán a salir tras las próximas ejecuciones del radar.':'Todavía no hay rachas corregidas con EV positivo.')+'</div>';
    h+=lhUI(L);
    h+='<div class="rs-i">'+numI("cmin","Cuota mín.")+numI("cmax","Cuota máx.")+numI("emin","EV mín. (%)")+numI("emax","EV máx. (%)")+'</div>';
    h+='<div class="ra-l">Quién</div>'+chips([["todos","Todos"],["jugador","Jugadores"],["equipo","Equipos"]],RA.rtipo,"raSet.bind(null,'rtipo')");
    h+='<div class="ra-l">Dificultad</div><div class="ra-f">'+NIV.map(function(n){return '<button type="button" class="'+(RA.rn[n[0]]?'on':'')+'" onclick="raRNiv(\''+n[0]+'\')">'+n[1]+'</button>'}).join("")+'</div>';
    var c1=num(RA.cmin),c2=num(RA.cmax),e1=num(RA.emin),e2=num(RA.emax);
    var F=L.filter(function(x){
      if(!RA.rn[x.nivel])return false;
      if(!lhOk(x))return false;
      if(RA.rtipo!=="todos"&&x.tipo!==RA.rtipo)return false;
      if(c1!=null&&x.mejor<c1)return false;
      if(c2!=null&&x.mejor>c2)return false;
      if(e1!=null&&x.ev*100<e1)return false;
      if(e2!=null&&x.ev*100>e2)return false;
      return true;
    });
    var r=resumen(F);
    h+='<div class="rs-g"><div><b>'+r.n+'</b><span>Apuestas</span></div><div><b>'+(r.n?Math.round(100*r.a/r.n)+"%":"—")+'</b><span>Acierto</span></div><div><b class="'+cl(r.b)+'">'+(r.n?sg(r.b,2):"—")+'</b><span>Beneficio</span></div><div><b class="'+cl(r.b)+'">'+(r.n?sg(100*r.b/r.n,1)+"%":"—")+'</b><span>Rentabilidad</span></div></div>';
    if(r.v)h+='<p class="ra-nt">'+r.v+' anuladas (no jugó o aplazado), no cuentan.</p>';
    if(!F.length)return h+'<div class="empty">Ninguna con estos filtros.</div>';
    h+=curva(F);
    h+=tramos(F,function(x){return x.ev*100},[0,5,10,20,50],"Por EV",function(v){return v+"%"});
    h+=tramos(F,function(x){return x.mejor},[1,1.3,1.5,2,3],"Por cuota",function(v){return f2(v)});
    var M=Object.assign({},MKE,MKJ);
    var Z=F.slice().sort(function(a,b){return b.ts-a.ts});
    h+='<div class="ra-l">Últimas ('+Math.min(Z.length,RA.max)+' de '+Z.length+')</div>';
    h+=Z.slice(0,RA.max).map(function(x){
      var e=(x.res||{}).estado,t=e==="acierto"?'<em class="ok">✅ '+sg(x.mejor-1,2)+'</em>':e==="fallo"?'<em class="ko">❌ −1</em>':'<em class="no">'+(e==="no jugó"?(x.res.motivo==="suplente"?"Suplente":"No jugó"):"Aplazado")+'</em>';
      return '<div class="rs-r"><div><b>'+E(x.nombre||x.equipo)+'</b> · '+E(mkt(x))+'<small>'+E(x.local)+' – '+E(x.visitante)+' · '+E(x.hora)+' · cuota '+f2(x.mejor)+' ('+E(x.casa||"")+') · EV +'+Math.round(x.ev*100)+'%'+(x.res&&x.res.valor!=null?' · salió '+x.res.valor:'')+'</small></div>'+t+'</div>';
    }).join("");
    if(Z.length>RA.max)h+='<button type="button" class="ra-mas" onclick="raMas()">Ver más ('+(Z.length-RA.max)+')</button>';
    return h;
  }
  window.rachasHtml=function(){
    carga();
    var h='<h2>Rachas</h2>';
    if(!RA.data)return h+'<div class="empty">Cargando…</div>';
    if(RA.sub==="hoy")return hoyHtml(h);
    if(RA.sub==="ayer")return ayerHtml(h);
    if(RA.sub==="res")return resHtml(h);
    var L=(RA.data.items||[]).concat(window.raP1?window.raP1("racha"):[]);   // 1ª parte en pruebas (app55.js): solo administrador
    if(!L.length)return h+'<div class="empty">'+(RA.data.vacio?'Todavía no hay datos de rachas. Aparecerán tras la próxima ejecución del radar.':'Ahora mismo no hay rachas que cumplan las reglas.')+'</div>';
    var dias=[],mks={};
    L.forEach(function(x){if(dias.indexOf(x.dia)<0)dias.push(x.dia);mks[x.mercado]=1});
    dias.sort();
    var MKT=Object.assign({},MKE,MKJ);
    h+='<p class="ra-nt">Racha viva = veces seguidas que se ha cumplido la línea hasta el último partido. También salen patrones tipo 5/6 o 6/7. Actualizado '+E(RA.data.updated_at||"")+'.</p>';
    h+=chips([["ligas","Por ligas"],["buscar","Buscador"],["hoy","Hoy"],["ayer","Ayer"],["res","Resultados"]],RA.sub,"raSet.bind(null,'sub')");
    h+='<div class="ra-l">Día</div>'+chips([["todos","Todos"]].concat(dias.map(function(d){return [d,diaL(d)]})),RA.dia,"raSet.bind(null,'dia')");
    if(RA.sub==="buscar"){
      h+='<div class="ra-l">Quién</div>'+chips([["todos","Todos"],["jugador","Jugadores"],["equipo","Equipos"]],RA.tipo,"raSet.bind(null,'tipo')");
      h+='<div class="ra-l">Mercado</div>'+chips([["todos","Todos"]].concat(Object.keys(mks).sort().map(function(k){return [k,MKT[k]||k]})),RA.mk,"raSet.bind(null,'mk')");
    }
    h+='<div class="ra-l">Dificultad</div><div class="ra-f">'+NIV.map(function(n){return '<button type="button" class="'+(RA.niv[n[0]]?'on':'')+'" onclick="raNiv(\''+n[0]+'\')">'+n[1]+'</button>'}).join("")+'<button type="button" class="'+(RA.cuota?'on':'')+'" onclick="raSet(\'cuota\','+(RA.cuota?0:1)+')">Solo con cuota</button></div>';
    h+='<div class="rs-i">'+numI("qmin","Cuota mínima")+'</div>'+lhUI(L);
    h+='<div class="ra-l">Ordenar por</div>'+chips([["prob","Probabilidad"],["ev","EV"],["racha","Racha"]],RA.ord,"raSet.bind(null,'ord')");
    var F=L.filter(function(x){
      if(RA.dia!=="todos"&&x.dia!==RA.dia)return false;
      if(RA.tipo!=="todos"&&x.tipo!==RA.tipo)return false;
      if(RA.mk!=="todos"&&x.mercado!==RA.mk)return false;
      if(!RA.niv[x.nivel])return false;
      if(RA.cuota&&!x.mejor)return false;
      if(!qOk(x))return false;
      if(!lhOk(x))return false;
      return true;
    });
    F.sort(function(a,b){
      if(RA.ord==="ev"){var ea=a.ev==null?-9:a.ev,eb=b.ev==null?-9:b.ev;if(ea!==eb)return eb-ea}
      else if(RA.ord==="racha"){if(b.viva!==a.viva)return b.viva-a.viva}
      return b.prob-a.prob||a.ts-b.ts;
    });
    h+='<div class="ra-l">'+F.length+' rachas</div>';
    if(!F.length)return h+'<div class="empty">Ninguna con estos filtros.</div>';
    if(RA.sub==="ligas")return h+porLigas(F,RA.ord);
    h+=F.slice(0,RA.max).map(fila).join("");
    if(F.length>RA.max)h+='<button type="button" class="ra-mas" onclick="raMas()">Ver más ('+(F.length-RA.max)+')</button>';
    h+='<p class="ra-nt">La probabilidad es una estimación del modelo con el historial de los últimos partidos; no es una garantía. Las faltas cometidas de jugadores no se incluyen porque sus rachas no aportan información.</p>';
    return h;
  };
  window.RAX={chips:chips,numI:numI,num:num,E:E,f2:f2,diaL:diaL,MKJ:MKJ,MKE:MKE,porLigas:porLigas,cmpOrd:cmpOrd,ficha:ficha,qOk:qOk,lhOk:lhOk,lhUI:lhUI};
  // icono de la pestaña Racha en el menú superior
  var ICO={
    radar:'<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4.5"/><path d="M12 12l6-6"/>',
    rachas:'<path d="M12 3c1 3.5 5 5.5 5 10a5 5 0 0 1-10 0c0-2 1-3 2-4 .3 1.5 1 2.2 2 2.5C11 9 11 6 12 3z"/>',
    errores:'<path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18v.5"/>'
  };
  nav=function(){
    var n=document.getElementById("nav");
    n.innerHTML=TABS.map(function(t){
      return '<button role="tab" data-t="'+t[0]+'" aria-selected="'+(S.tab===t[0])+'"><svg viewBox="0 0 24 24">'+(ICO[t[0]]||"")+'</svg>'+t[1]+'</button>';
    }).join("");
    n.onclick=function(e){
      var b=e.target.closest?e.target.closest("button[data-t]"):null;
      if(b){S.tab=b.getAttribute("data-t");draw()}
    };
  };
})();
