// Calibración v2 del radar (22/12/2026).
// 1) EV ajustado: con los picks de la regla v1 (5.900 resueltos) el EV mostrado salía ~8 puntos por encima del real.
//    Se resta ese margen y se corrige la probabilidad para que cuadre con la cuota: un solo EV en las tarjetas.
// 2) Radar: dentro de cada partido se ordena por EV de mayor a menor (antes, por probabilidad).
// 3) Estadística (solo administrador): tabla "Por tramo de EV ajustado" y tabla de "prueba limpia" (picks desde el corte).
// 4) Segunda estimación (22/12/2026): probabilidad = mezcla de la del radar y una Poisson con la media por partido.
//    Solo en los mercados donde mejoró en la prueba: remates, córners y remates a puerta de equipo; faltas y entradas de jugador.
//    En esos mercados el modelo ya está ajustado contra el resultado, así que no se resta el 8 % extra.
// Lo guardado en historial.json no se toca: el ajuste se calcula al mostrarlo.
(function(){
  window.EV_AJUSTE=0.08;            // puntos de EV (0,08 = 8 %) que se restan
  window.EV_AJ_DESDE="2026-12-22";  // inicio de la prueba limpia
  window.EV_AJ_REVISION=2000;       // resueltas nuevas para volver a revisar el ajuste
  window.P2_COEF=[-0.4130,1.0317,0.2374];   // ajustados con 2.159 picks resueltos de la regla v1 (hasta el 21/12)
  window.P2_MK={"equipo|shots":1,"equipo|corners":1,"equipo|sot":1,"jugador|fouls":1,"jugador|tk":1};
  function adm(){return !!(window.CUENTA&&window.CUENTA.admin)}
  function lgt(p){p=Math.min(0.98,Math.max(0.02,p));return Math.log(p/(1-p))}
  function poisGe(l,k){ // P(X>=k) con X~Poisson(l)
    if(!(l>0))return 0.02;
    var t=Math.exp(-l),s=0,i;
    for(i=0;i<k;i++){s+=t;t=t*l/(i+1)}
    return 1-s;
  }
  // x: pick con tipo, mercado, sentido, linea, media, serie (guardados en historial). Devuelve la nueva probabilidad o null.
  window.p2de=function(x,p0){
    try{
      if(!x||!window.P2_MK[x.tipo+"|"+x.mercado]||x.sentido==="under"||x.mas)return null;
      var ln=x.linea,m=x.media,sr=x.serie;
      if(ln==null||!(m>0)||!sr||sr.length<5||!(p0>0))return null;
      var m10=sr.reduce(function(a,b){return a+b},0)/sr.length;
      var k=(ln%1)?Math.ceil(ln):ln;
      var pp=poisGe((m+m10)/2,k),b=window.P2_COEF;
      var z=b[0]+b[1]*lgt(p0)+b[2]*lgt(pp);
      return Math.min(0.98,Math.max(0.02,1/(1+Math.exp(-z))));
    }catch(e){return null}
  };
  // lo que pasa al radar: la probabilidad base de la que parte el EV y los puntos que se restan
  window.baseEV=function(x,p0){
    var p2=window.p2de(x,p0);
    return p2!=null?{p:p2,aj:0,nuevo:true}:{p:p0,aj:window.EV_AJUSTE,nuevo:false};
  };
  // deHist: el radar no guarda mercado/línea/media/serie en las tarjetas; se añaden aquí
  var dh0=window.deHist;
  if(typeof dh0==="function"){
    window.deHist=deHist=function(r){
      var o=dh0(r);
      o.mk2={tipo:r.tipo,mercado:r.mercado,sentido:r.sentido,linea:r.linea,media:r.media,serie:r.serie,mas:r.mas};
      return o;
    };
  }

  // ---- 1) EV y probabilidad ajustados en las tarjetas ----
  var prep0=window.prep;
  if(typeof prep0==="function"){
    window.prep=prep=function(c){
      if(c&&c._po!=null)c.prob=c._po;          // siempre se parte de la probabilidad original
      var r=prep0(c);
      try{
        if(c&&c.best&&c.best.c>1&&c.prob>0){
          if(c._po==null)c._po=c.prob;
          var be=window.baseEV(c.mk2,c._po),aj=be.aj,pt=be.p;
          c._evo=c._po*c.best.c-1;              // EV original
          c._p2=be.nuevo;
          // el selector "EV a usar" (app34) guarda sus propios EV: se recalculan con la misma base
          if(c.A)c.A.ev=pt*c.A.best.c-1-aj;
          if(c.M&&c.M!==c.A)c.M.ev=pt*c.M.best.c-1-aj;
          var ev=pt*c.best.c-1-aj;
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
      var be=window.baseEV(r,r.prob),e=(be.p*cuo(r)-1-be.aj)*100;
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
  // comparación de la segunda estimación con la del radar (solo picks de los mercados donde se aplica)
  function p2tabla(L){
    function ll(p,y){p=Math.min(0.999,Math.max(0.001,p));return -(y*Math.log(p)+(1-y)*Math.log(1-p))}
    function fila(nom,S){
      var n=0,a=0,b=0,roi=0,e2=0;
      S.forEach(function(r){
        var p2=window.p2de(r,r.prob);if(p2==null)return;
        var y=r.estado==="ganada"?1:0,c=cuo(r);
        n++;a+=ll(r.prob,y);b+=ll(p2,y);roi+=y?c-1:-1;e2+=p2*c-1;
      });
      if(!n)return [nom,0,"-","-","-","-"];
      var sg=function(x){return (x>=0?"+":"")+(x*100).toFixed(1)+" %"};
      return [nom,n,(a/n).toFixed(4),(b/n).toFixed(4),sg(e2/n),sg(roi/n)];
    }
    var c=window.EV_AJ_DESDE;
    var pre=L.filter(function(r){return fmd(r)<c&&(r.estado==="ganada"||r.estado==="perdida")});
    var post=L.filter(function(r){return fmd(r)>=c&&(r.estado==="ganada"||r.estado==="perdida")});
    var h='<h3 class="h3r">Segunda estimación (Poisson) <span class="bd">solo admin</span></h3>';
    h+='<div class="upd">Solo mercados donde se aplica: remates, córners y remates a puerta de equipo; faltas y entradas de jugador. «Error» = log-loss (más bajo es mejor). Hasta el '+c.slice(8)+'/'+c.slice(5,7)+' los coeficientes se ajustaron con estos mismos picks, así que esa fila es optimista. La fila de la derecha, desde esa fecha, es la prueba limpia.</div>';
    h+=tabla(["Periodo","Sel.","Error actual","Error nuevo","EV esperado","ROI real"],[fila("Hasta el "+c.slice(8)+"/"+c.slice(5,7),pre),fila("Desde el "+c.slice(8)+"/"+c.slice(5,7),post)]);
    return h;
  }
  function bloque(){
    var all=(window.R&&R.data)||[];
    if(!all.length||typeof pubSet!=="function")return "";
    var allV=all.filter(function(r){var f=(window.RV&&RV.f.ver)||"";return f===""||(r.regla||"v0")===f});
    var pub=pubSet(allV);
    var L=allV.filter(function(r){return pub[kf(r)]&&enPer(fmd(r))&&cuo(r)>0}).filter(okF);
    var a=filas(L,null),b=filas(L,window.EV_AJ_DESDE);
    var h='<h3 class="h3r">Por tramo de EV ajustado <span class="bd">solo admin</span></h3>';
    h+='<div class="upd">EV ajustado = EV mostrado antes − '+Math.round(window.EV_AJUSTE*100)+' puntos. La idea es que «EV esperado» y «ROI real» se parezcan. En los mercados con segunda estimación (ver tabla de abajo) no se resta nada. Con datos anteriores al '+window.EV_AJ_DESDE.slice(8)+'/'+window.EV_AJ_DESDE.slice(5,7)+' el ajuste se calculó con esos mismos picks, así que se ve mejor de lo que será. En gris, menos de 30 resueltas.</div>';
    h+=tabla(CAB,a.rows);
    h+='<h3 class="h3r">Prueba limpia desde el '+window.EV_AJ_DESDE.slice(8)+'/'+window.EV_AJ_DESDE.slice(5,7)+' <span class="bd">solo admin</span></h3>';
    h+='<div class="upd">Solo picks que empezaron a contar después de fijar el ajuste. Esta tabla decide si el ajuste se mantiene, cambia o se quita. Resueltas: <b>'+b.total+' de '+window.EV_AJ_REVISION+'</b> para la próxima revisión'+(b.total>=window.EV_AJ_REVISION?' — <b>toca revisar</b>':'')+'.</div>';
    h+=tabla(CAB,b.rows);
    h+=p2tabla(L);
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
