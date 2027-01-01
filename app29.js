// Resultados de errores de cuota (los pinta app57 dentro de Errores)
// y clasificación por casas de las selecciones. No cambia ninguna cifra existente.
var ES={sec:"sel",casa:""};
(function(){
  var MKE={corners:"córners",cards:"tarjetas",fouls:"faltas",shots:"remates",sot:"remates a puerta",goals:"goles",goals1:"goles 1ª parte",corners1:"córners 1ª parte",cards1:"tarjetas 1ª parte",offsides:"fueras de juego",drawn:"faltas recibidas",saves:"paradas",tk:"entradas"};
  var TPE={jugador:"Jugador",equipo:"Equipo",total:"Total del partido"};
  function okE(x){if(x.c>5&&x.ref>=2.5)return false;return x.c<=3?x.gap>=0.30:x.gap>=0.70}
  function credE(r){return (r.serie||[]).some(okE)||okE(r.primera)}
  function casaDe(r,fb){var s=r[R.base]||r.primera||{};return (s.casas&&s.casas[0])||s.b||"—"}
  function fila(n,a,extra){
    var res=a.g+a.p;
    var cls=res<30?' style="color:var(--mu)"':"";
    return ['<span'+cls+'>'+esc(n)+'</span>',a.g+a.p+a.n+a.pen+a.rev,a.g,a.p,a.n,a.pen+a.rev,pct(a.g,res),bn(a.b),res?Math.round(a.b*100/res)+"%":"-"];
  }
  var CAB=["","Total","G","P","N","Pte.","Acierto","Benef.","ROI"];
  function grupos(L,fn,orden){
    var G={};
    L.forEach(function(r){var k=fn(r);if(k==null)return;suma(G[k]=G[k]||acc(),r)});
    var ks=orden||Object.keys(G).sort(function(a,b){
      var A=G[a],B=G[b];return (B.g+B.p+B.n+B.pen+B.rev)-(A.g+A.p+A.n+A.pen+A.rev)});
    return ks.filter(function(k){return G[k]}).map(function(k){return fila(k,G[k])});
  }
  function cargaE(){
    if(ER.data||ER.cargando)return;
    ER.cargando=true;
    fetch("errores.json?t="+Date.now()).then(function(r){return r.json()}).catch(function(){return {sel:{}}}).then(function(j){ER.data=j;ER.cargando=false;if(S.tab==="errores")draw()});
  }
  function esNum(v){v=String(v==null?"":v).replace(",",".").trim();if(v==="")return null;var n=parseFloat(v);return isNaN(n)?null:n}
  window.esN=function(k,v){ES[k]=v;draw()};
  // rentabilidad por EV en tramos de 10 puntos; ev(r) = fraccion o null
  window.evDiez=function(L,ev){
    var G={},sin=0;
    L.forEach(function(r){
      if(r.estado!=="ganada"&&r.estado!=="perdida")return;
      var e=ev(r);if(e==null){sin++;return}
      var k=e<0?-1:Math.min(10,Math.floor(e*10+1e-9));
      suma(G[k]=G[k]||acc(),r);
    });
    var ks=Object.keys(G).map(Number).sort(function(a,b){return a-b});
    var h='<h3 class="h3r">Rentabilidad por EV</h3>';
    if(!ks.length)return h+'<div class="empty">Todavía no hay ninguno resuelto con estos filtros.</div>';
    h+=tabla(["EV","G","P","Acierto","Benef.","ROI"],ks.map(function(k){
      var a=G[k],n=a.g+a.p,t=k<0?"negativo":k===10?"100 % o más":k*10+" a "+(k+1)*10+" %";
      return ['<span'+(n<30?' style="color:var(--mu)"':'')+'>'+t+'</span>',a.g,a.p,pct(a.g,n),bn(a.b),Math.round(a.b*100/n)+"%"];
    }));
    return h+(sin?'<div class="upd">'+sin+' sin EV calculado: no salen en esta tabla.</div>':'');
  };
  // o: {tit, base: lista ya filtrada (radar) o nada (usa ER.data), ev(r), txtEv, extra(L)}
  window.errStats=function(o){
    var evDe=o.ev||function(r){return window.evErr(r,cuo(r))};
    var h='<h2>'+esc(o.tit)+'</h2>';
    h+=chips(PERS,R.per,"rP");
    h+='<div class="upd">Cuota usada en el balance</div>'+chips(BASES,R.base,"rB");
    if(!o.base){
    if(!ER.data){cargaE();return h+'<div class="empty">Cargando...</div>'}
    var CU=window.CUENTA;
    if(CU&&CU.ok&&!(CU.cur&&CU.cur.cargado)){CU.curCargar();return h+'<div class="empty">Cargando...</div>'}
    }
    var all=o.base||Object.keys(ER.data.sel||{}).map(function(k){var r=ER.data.sel[k];r._k=k;return r});
    var base=all.filter(function(r){return (o.base||(window.efPub&&efPub(r)&&pubTs(r)>=window.DESDE_MANUAL))&&enPer(fmd(r))&&cuo(r)>0});
    var casas={};base.forEach(function(r){casas[casaDe(r)]=1});
    var lc=[["","Todas"]].concat(Object.keys(casas).sort().map(function(c){return [c,c]}));
    if(ES.casa&&!casas[ES.casa])ES.casa="";
    h+='<div class="upd">Casa</div>'+chips(lc,ES.casa,"esC");
    var L=ES.casa?base.filter(function(r){return casaDe(r)===ES.casa}):base;
    var emin=esNum(ES.emin),emax=esNum(ES.emax);
    h+='<div class="rs-i"><label>EV mín. (%)<input type="text" inputmode="decimal" placeholder="—" value="'+esc(ES.emin||"")+'" onchange="esN(\'emin\',this.value)"></label><label>EV máx. (%)<input type="text" inputmode="decimal" placeholder="—" value="'+esc(ES.emax||"")+'" onchange="esN(\'emax\',this.value)"></label></div>';
    if(emin!=null||emax!=null){
      L=L.filter(function(r){var e=evDe(r);if(e==null)return false;e=e*100;return (emin==null||e>=emin)&&(emax==null||e<=emax)});
      h+='<div class="upd">Filtrado por EV'+(emin!=null?' desde '+String(emin).replace(".",",")+' %':'')+(emax!=null?' hasta '+String(emax).replace(".",",")+' %':'')+'. '+(o.txtEv||'El EV se calcula igual que en el Radar, con la cuota elegida.')+'</div>';
    }
    var A=acc();L.forEach(function(r){suma(A,r)});
    var res=A.g+A.p;
    h+='<div class="sum"><div><span>Acierto</span><b>'+pct(A.g,res)+'</b></div><div><span>Beneficio</span>'+bn(A.b)+'</div><div><span>ROI</span><b>'+(res?Math.round(A.b*100/res)+"%":"-")+'</b></div></div>';
    h+='<div class="upd">'+L.length+' detectados · '+A.g+' ganados · '+A.p+' perdidos · '+A.n+' nulos (suplente o suspendido) · '+(A.pen+A.rev)+' pendientes. Se resuelven unas 3 horas después del partido.</div>';
    h+=evDiez(L,evDe);
    if(!ES.casa){
      h+='<h3 class="h3r">Clasificación por casas (quién da la cuota más alta)</h3><div class="upd">En gris, menos de 30 resueltas: aún no es fiable.</div>';
      h+=tabla(CAB,grupos(L,function(r){return casaDe(r)}));
    }
    h+='<h3 class="h3r">Por tramo de cuota</h3>';
    var N=["hasta 2,00","2,00 a 3,00","3,00 a 5,00","más de 5,00"];
    h+=tabla(CAB,grupos(L,function(r){var c=cuo(r);return c<=2?N[0]:c<=3?N[1]:c<=5?N[2]:N[3]},N));
    h+='<h3 class="h3r">Por mercado</h3>'+tabla(CAB,grupos(L,function(r){return (TPE[r.tipo]||r.tipo)+" · "+(MKE[r.mercado]||r.mercado)}));
    h+='<h3 class="h3r">Por tipo</h3>'+tabla(CAB,grupos(L,function(r){return TPE[r.tipo]||r.tipo}));
    var D=L.slice().sort(function(a,b){return String(b.primera.t).localeCompare(String(a.primera.t))}).slice(0,30);
    if(D.length){
      var ic={ganada:"✓ ganada",perdida:"✗ perdida",nula:"nula",pendiente:"pendiente",revisar:"a revisar"};
      h+='<h3 class="h3r">Últimos errores'+(ES.casa?' de '+esc(ES.casa):'')+'</h3>';
      h+=tabla(["Día","Suceso","Cuota","EV","Casa","Resultado"],D.map(function(r){
        var ev=evDe(r);return [String(r.inicio).slice(8,10)+"/"+String(r.inicio).slice(5,7),esc(r.suceso),String(cuo(r).toFixed(2)).replace(".",","),ev==null?"-":Math.round(ev*100)+"%",esc(casaDe(r)),ic[r.estado]||r.estado];
      }));
    }
    if(o.extra)h+=o.extra();
    h+='<p class="upd">Ojo: con pocos datos no se puede sacar conclusiones. Un error de cuota no garantiza ganar dinero: las casas pueden limitar la apuesta, anularla o corregir la cuota.</p>';
    return h;
  }
  function rankSel(){
    if(!R.data||!R.data.length)return "";
    var all=R.data.filter(function(r){return RV.f.ver===""||(r.regla||"v0")===RV.f.ver});
    var pub=pubSet(all);
    var L=all.filter(function(r){return pub[kf(r)]&&enPer(fmd(r))&&cuo(r)>0});
    var rows=grupos(L,function(r){var b=(r[R.base]||{}).b;return b||null});
    if(!rows.length)return "";
    return '<h2>Clasificación por casas</h2><div class="upd">Casa que daba la mejor cuota en cada selección publicada. Sigue el periodo y la cuota de arriba. En gris, menos de 30 resueltas.</div>'+tabla(CAB,rows);
  }
  window.esS=function(s){ES.sec=s;draw();window.scrollTo(0,0)};
  window.esC=function(c){ES.casa=c;draw()};
  var r1=resultados;
  resultados=function(){
    var h=r1();
    var rk="";
    try{rk=rankSel()}catch(e){}
    return h+rk;
  };
})();
