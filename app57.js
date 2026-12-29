// Errores: 4 subpestañas (Radar, Atípicas, Remates y FEO) y, dentro de cada una, Activas y Resultados.
// Las pantallas son las de siempre (app28, app29, app32 y app56); aquí se decide qué errores entran en cada una.
(function(){
  var SUB=[["rad","Radar"],["atip","Atípicas"],["rem","Remates"],["feo","FEO"]],NOM={};
  SUB.forEach(function(x){NOM[x[0]]=x[1]});
  ER.sub="rad";ER.vi="act";
  var st=document.createElement("style");
  st.textContent=".e57{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin:12px 0 8px}"+
   ".e57 button{border:1px solid var(--line);background:#fff;color:#334155;border-radius:12px;padding:11px 2px;font:inherit;font-size:14px;font-weight:800;cursor:pointer}"+
   ".e57 button.on{background:var(--navy,#081b35);border-color:var(--navy,#081b35);color:#fff}"+
   ".e57v{display:grid;grid-template-columns:1fr 1fr;background:#dfe6ee;border-radius:12px;padding:4px;margin:0 0 12px}"+
   ".e57v button{border:0;background:transparent;color:#475569;border-radius:9px;padding:9px 4px;font:inherit;font-size:14px;font-weight:700;cursor:pointer}"+
   ".e57v button.on{background:#fff;color:#0e7a3f;box-shadow:0 1px 3px rgba(15,28,46,.18)}";
  document.head.appendChild(st);
  function adm(){return !!(window.CUENTA&&CUENTA.admin)}
  function T(s){var d=Date.parse(s);return isNaN(d)?0:d}

  // ---- selecciones del radar tal como están guardadas (las mismas que usa Estadística, sin volver a descargarlas) ----
  var RAW={},CRUDO=null;
  var d0=deHist;
  deHist=function(r){RAW[kf(r)]=r;CRUDO=null;return d0(r)};
  function crudo(){return CRUDO||(CRUDO=Object.keys(RAW).map(function(k){return RAW[k]}))}
  function radPub(){var a=crudo(),pub=pubSet(a);return a.filter(function(r){return pub[kf(r)]})}
  // claves "partido|suceso" que ya están en la subpestaña Radar
  function enRadar(){
    var o={};
    radPub().forEach(function(r){if(esErr(r))o[kf(r)]=1});
    S.data.forEach(function(c){if(c.gap>0.25&&!c.empez)o[kf(c)]=1});
    return o;
  }
  // el EV que se ve en el Radar, con la cuota elegida
  function evRad(r){var b=window.baseEV?window.baseEV(r,r.prob):{p:r.prob,aj:0};return b.p*cuo(r)-1-b.aj}

  // ---- qué errores entran en cada subpestaña ----
  function lista(sub){
    var d=ER.data.sel||{},at=SHX.listo()?SHX.atipicas():{},o={};
    if(sub==="atip"){
      if(ER.vi!=="res")return at;
      var j=SHX.listo()?SHX.junta():{};
      Object.keys(at).forEach(function(k){o[k]=j[k]});
      return o;
    }
    var rad=enRadar();
    Object.keys(d).forEach(function(k){
      var r=d[k];
      if(at[k]||(r.mercado==="shots")!==(sub==="rem")||rad[kf(r)])return;
      o[k]=r;
    });
    return o;
  }
  // los botones de administrador que cambian varios a la vez solo tocan los de su subpestaña
  window.erAmbito=function(k){
    if(!NOM[ER.sub]||!ER.data)return true;
    return !!lista(ER.sub)[k];
  };

  // ---- cada subpestaña guarda sus propios filtros ----
  var F={};
  SUB.forEach(function(x){F[x[0]]={p:{casa:"",cmin:"",cmax:"",dmin:"",ord:"pub"},fp:"fut",fs:"pub",e:{casa:"",emin:"",emax:""}}});
  function guarda(){var f=F[ER.sub];if(f){f.p=ER.p;f.fp=ER.fp;f.fs=ER.fs;f.e={casa:ES.casa,emin:ES.emin,emax:ES.emax}}}
  function pone(s){var f=F[s];if(f){ER.p=f.p;ER.fp=f.fp;ER.fs=f.fs;ES.casa=f.e.casa;ES.emin=f.e.emin;ES.emax=f.e.emax}}
  var TD=0;
  window.erS=function(s){
    guarda();ER.sub=s;pone(s);
    if(s!=="rad"){
      if(ER.data&&Date.now()-TD>300000)ER.data=null;   // se renueva como mucho cada 5 minutos
      if(window.CUENTA)CUENTA.curCargar(true);
    }
    draw();
  };
  window.erVi=function(v){ER.vi=v;draw()};

  function cab(){
    var h='<div class="e57">'+SUB.map(function(x){return '<button type="button" class="'+(ER.sub===x[0]?"on":"")+'" onclick="erS(\''+x[0]+'\')">'+x[1]+'</button>'}).join("")+'</div>';
    if(ER.sub==="todos")return h;
    return h+'<div class="e57v">'+[["act","Activas"],["res","Resultados"]].map(function(x){return '<button type="button" class="'+(ER.vi===x[0]?"on":"")+'" onclick="erVi(\''+x[0]+'\')">'+x[1]+'</button>'}).join("")+'</div>';
  }
  function espera(t){return '<h2>'+t+'</h2><div class="empty">Cargando...</div>'}
  function resRadar(){
    var pub=radPub(),L=pub.filter(esErr);
    return errStats({tit:"Radar · Resultados",base:L,ev:evRad,txtEv:"El EV es el que se ve en el Radar, con la cuota elegida.",extra:function(){
      var e=acc(),o=acc();
      pub.forEach(function(r){if(enPer(fmd(r))&&cuo(r)>0)suma(esErr(r)?e:o,r)});
      function f(n,a){var s=a.g+a.p;return [n,a.g,a.p,a.n,pct(a.g,s),bn(a.b),s?Math.round(a.b*100/s)+"%":"-"]}
      return '<h3 class="h3r">Con error de cuota y resto</h3>'+tabla(["Grupo","G","P","N","Acierto","Benef.","ROI"],[f("Con error de cuota",e),f("Resto",o)]);
    }});
  }
  errores=function(){
    if(ER.sub==="todos"&&!adm())ER.sub="feo";
    var s=ER.sub,h=cab(),res=ER.vi==="res",t=NOM[s]+(res?" · Resultados":"");
    if(s==="todos")return h+ERX.todos();
    if(s==="rad")return h+(res?resRadar():ERX.selec().replace(/<h2>.*?<\/h2>/,"<h2>Radar</h2>"));
    SHX.carga();
    if(!ER.data){TD=Date.now();ERX.cargar();return h+espera(t)}
    if(!SHX.listo())return h+espera(t);
    if(!ERX.curLista()){CUENTA.curCargar();return h+espera(t)}
    // la limpieza de descartes antiguos necesita la lista entera, no la de una subpestaña
    if(adm()&&!ER.limpio)ERX.fuera();
    var lim=ER.limpio;ER.limpio=true;
    try{
      h+=SHX.con(lista(s),function(){
        if(res)return s==="rem"?remStats():errStats({tit:t});
        var x=ERX.fuera().replace(/<h2>.*?<\/h2>/,"<h2>"+t+"</h2>");
        return s==="atip"?x.replace(/<div class="erf"><div><label>Reiniciar revisión<\/label>.*?<\/button><\/div><\/div>/,""):x;
      });
    }finally{ER.limpio=lim}
    if(!res&&s!=="atip"&&adm())h+='<div class="chips"><button type="button" onclick="erS(\'todos\')">Revisar todos los mercados (solo admin)</button></div>';
    return h;
  };
  try{if(S.data&&S.data.length&&S.tab==="errores")draw()}catch(e){}
})();
