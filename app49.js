// Calibración v2 del radar (22/12/2026).
// 1) EV ajustado: con los picks de la regla v1 (5.900 resueltos) el EV mostrado salía ~8 puntos por encima del real.
//    Se resta ese margen y se corrige la probabilidad para que cuadre con la cuota: un solo EV en las tarjetas.
// 2) Radar: dentro de cada partido se ordena por EV de mayor a menor (antes, por probabilidad).
// 3) Estadística (solo administrador): tabla "Por tramo de EV ajustado" y tabla de "prueba limpia" (picks desde el corte).
// Lo guardado en historial.json no se toca: el ajuste se calcula al mostrarlo.
(function(){
  window.EV_AJUSTE=0.08;            // puntos de EV (0,08 = 8 %) que se restan
  window.EV_AJ_DESDE="2026-12-22";  // inicio de la prueba limpia
  window.EV_AJ_REVISION=2000;       // resueltas nuevas para volver a revisar el ajuste
  function adm(){return !!(window.CUENTA&&window.CUENTA.admin)}

  // ---- 1) EV y probabilidad ajustados en las tarjetas ----
  var prep0=window.prep;
  if(typeof prep0==="function"){
    window.prep=prep=function(c){
      if(c&&c._po!=null)c.prob=c._po;          // siempre se parte de la probabilidad original
      var r=prep0(c);
      try{
        if(c&&c.best&&c.best.c>1&&c.prob>0){
          if(c._po==null)c._po=c.prob;
          var aj=window.EV_AJUSTE;
          c._evo=c.prob*c.best.c-1;             // EV original
          // el selector "EV a usar" (app34) guarda sus propios EV: se ajustan también
          if(c.A)c.A.ev-=aj;
          if(c.M&&c.M!==c.A)c.M.ev-=aj;
          var ev=c._evo-aj;
          var p=Math.min(0.98,Math.max(0.02,(1+ev)/c.best.c));
          c.prob=p;c.ev=p*c.best.c-1;c.fair=1/p;
        }
      }catch(e){}
      return r;
    };
  }
  // data ya cargada antes de este archivo
  try{if(window.S&&S.data&&S.data.length)S.data.forEach(function(c){window.prep(c)})}catch(e){}

  // etiqueta de la tarjeta
  var cb0=window.cbody;
  if(typeof cb0==="function"){
    window.cbody=cbody=function(c){
      var h=cb0(c);
      return adm()?h.replace('<span>EV</span>','<span>EV ajust.</span>'):h;
    };
  }

  var k0=window.k2html;
  if(typeof k0==="function"){
    window.k2html=k2html=function(c){
      var h=k0(c);
      return (adm()&&c&&c._po!=null)?h.replace('<u>EV</u>','<u>EV ajust.</u>'):h;
    };
  }

  // ---- 2) orden por defecto: EV de mayor a menor ----
  if(window.S&&S.ord==="prob")S.ord="ev";

  // ---- 3) Estadística (solo administrador) ----
  var N=["negativo","0 a 5 %","5 a 10 %","10 a 20 %","20 % o más"],CT=[0,5,10,20];
  function tr(v){for(var i=0;i<CT.length;i++)if(v<CT[i])return N[i];return N[CT.length]}
  var RNG={
    p:{lt65:[0,65],"65_70":[65,70],"70_75":[70,75],"75_80":[75,80],"80_85":[80,85],ge85:[85,101],ge80:[80,101]},
    c:{lt150:[0,1.5],"150_170":[1.5,1.7],"170_200":[1.7,2],ge200:[2,1e9]}
  };
  function dentro(v,rg){return v>=rg[0]&&v<rg[1]}
  // mismos filtros que el resto de la pestaña (EV y tramos se miden con el EV original, como los filtros de arriba)
  function okF(r){
    var f=(window.RV&&RV.f)||{};
    var e=(r.prob*cuo(r)-1)*100;
    if(f.evmin!==""&&f.evmin!=null&&e<f.evmin)return false;
    if(f.evmax!==""&&f.evmax!=null&&e>f.evmax)return false;
    if(f.p&&RNG.p[f.p]&&!dentro(r.prob*100,RNG.p[f.p]))return false;
    if(f.c&&RNG.c[f.c]&&!dentro(cuo(r),RNG.c[f.c]))return false;
    if(f.liga&&r.liga!==f.liga)return false;
    if(f.mk&&r.mercado!==f.mk)return false;
    if(f.tipo&&typeof tkey==="function"&&tkey(r)!==f.tipo)return false;
    return true;
  }
  function filas(L,corte){
    var G={},E={};
    N.forEach(function(n){G[n]=acc();E[n]=[]});
    L.forEach(function(r){
      if(r.estado!=="ganada"&&r.estado!=="perdida")return;
      if(corte&&!(fmd(r)>=corte))return;
      var e=(r.prob*cuo(r)-1-window.EV_AJUSTE)*100;
      var k=tr(e);
      suma(G[k],r);E[k].push(e);
    });
    var rows=[];
    N.forEach(function(n){
      var a=G[n],res=a.g+a.p;
      var me=res?E[n].reduce(function(s,x){return s+x},0)/res:0;
      var cls=res<30?' style="color:var(--mu)"':"";
      var sg=function(x){return (x>=0?"+":"")+Math.round(x)+" %"};
      rows.push(['<span'+cls+'>'+esc(n)+'</span>',res,res?sg(me):"-",res?sg(a.b*100/res):"-",bn(a.b)]);
    });
    return {rows:rows,total:N.reduce(function(s,n){return s+G[n].g+G[n].p},0)};
  }
  var CAB=["EV ajustado","Sel.","EV esperado","ROI real","Benef."];
  function bloque(){
    var all=(window.R&&R.data)||[];
    if(!all.length||typeof pubSet!=="function")return "";
    var allV=all.filter(function(r){var f=(window.RV&&RV.f.ver)||"";return f===""||(r.regla||"v0")===f});
    var pub=pubSet(allV);
    var L=allV.filter(function(r){return pub[kf(r)]&&enPer(fmd(r))&&cuo(r)>0}).filter(okF);
    var a=filas(L,null),b=filas(L,window.EV_AJ_DESDE);
    var h='<h3 class="h3r">Por tramo de EV ajustado <span class="bd">solo admin</span></h3>';
    h+='<div class="upd">EV ajustado = EV mostrado antes − '+Math.round(window.EV_AJUSTE*100)+' puntos. La idea es que «EV esperado» y «ROI real» se parezcan. Con datos anteriores al '+window.EV_AJ_DESDE.slice(8)+'/'+window.EV_AJ_DESDE.slice(5,7)+' el ajuste se calculó con esos mismos picks, así que se ve mejor de lo que será. En gris, menos de 30 resueltas.</div>';
    h+=tabla(CAB,a.rows);
    h+='<h3 class="h3r">Prueba limpia desde el '+window.EV_AJ_DESDE.slice(8)+'/'+window.EV_AJ_DESDE.slice(5,7)+' <span class="bd">solo admin</span></h3>';
    h+='<div class="upd">Solo picks que empezaron a contar después de fijar el ajuste. Esta tabla decide si el ajuste se mantiene, cambia o se quita. Resueltas: <b>'+b.total+' de '+window.EV_AJ_REVISION+'</b> para la próxima revisión'+(b.total>=window.EV_AJ_REVISION?' — <b>toca revisar</b>':'')+'.</div>';
    h+=tabla(CAB,b.rows);
    return h;
  }
  var r0=window.resultados;
  if(typeof r0==="function"){
    window.resultados=resultados=function(){
      var h=r0();
      try{
        if(!adm())return h;
        var sec=(window.ES&&ES.sec)||"sel";
        if(sec!=="sel")return h;
        var mk='<h3 class="h3r">Por tramo de probabilidad</h3>';
        var i=h.indexOf(mk);
        if(i<0)return h;
        return h.slice(0,i)+bloque()+h.slice(i);
      }catch(e){return h}
    };
  }
})();
