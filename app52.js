// CLV del radar (solo administrador): compara la cuota con la que se detectó el pick (primera lectura)
// con la de cierre (la más cercana al partido que se guardó; si no hay, la última lectura del pick). Cuota que baja después de detectarla = el mercado nos da la razón.
// No toca ningún dato guardado. Se mete en Estadística > Selecciones, antes de «Por tramo de probabilidad».
(function(){
  function adm(){return !!(window.CUENTA&&window.CUENTA.admin)}
  var T=[["EV mostrado negativo",-1e9,0],["0 a 10 %",0,10],["10 a 20 %",10,20],["20 % o más",20,1e9]];
  var B=[["Cuota bajó más de 3 %",0.03,1e9],["Casi igual (±3 %)",-0.03,0.03],["Cuota subió más de 3 %",-1e9,-0.03]];
  function pc(x){return (x>=0?"+":"")+(x*100).toFixed(1)+" %"}
  function clv(r){
    var a=r.primera&&r.primera.c,b=(r.cierre&&r.cierre.c)||(r.ultima&&r.ultima.c);
    if(!(a>1)||!(b>1))return null;
    return a/b-1;                      // positivo: la cuota bajó desde que la detectamos
  }
  function bloque(){
    var all=(window.R&&R.data)||[];
    if(!all.length)return "";
    var L=all.filter(function(r){
      return (r.regla||"v0")==="v1"&&(r.estado==="ganada"||r.estado==="perdida")&&clv(r)!==null&&cuo(r)>0
        &&(typeof enPer!=="function"||enPer(fmd(r)));
    });
    function fila(nom,s){
      var n=s.length;if(!n)return ['<span style="color:var(--mu)">'+nom+'</span>',0,"-","-","-"];
      var c=0,g=0,roi=0;
      s.forEach(function(r){c+=clv(r);if(r.estado==="ganada"){g++;roi+=r.primera.c-1}else roi-=1});
      return ['<span'+(n<30?' style="color:var(--mu)"':'')+'>'+nom+'</span>',n,pc(c/n),Math.round(g*100/n)+" %",pc(roi/n)];
    }
    var r1=T.map(function(t){return fila(t[0],L.filter(function(r){var e=(r.prob*cuo(r)-1)*100;return e>=t[1]&&e<t[2]}))});
    var r2=B.map(function(t){return fila(t[0],L.filter(function(r){var v=clv(r);return v>t[1]&&v<=t[2]||(t[1]===-0.03&&v>=-0.03&&v<=0.03)}))});
    var h='<h3 class="h3r">CLV: cuota al detectar frente al cierre <span class="bd">solo admin</span></h3>';
    h+='<div class="upd">CLV = cuota al detectar ÷ cuota de cierre − 1. El cierre es la última cuota leída antes del partido, aunque el pick ya no saliera en el radar; en los picks sin ese dato se usa la última lectura del pick. Si es positivo, el mercado se movió hacia nuestro precio. No es el cierre exacto de la casa: depende de cuándo fue la última pasada. ROI calculado con la cuota al detectar. Solo regla v1, resueltas del periodo elegido.</div>';
    h+=tabla(["Por EV mostrado","Sel.","CLV medio","Aciertos","ROI"],r1);
    h+=tabla(["Por movimiento de cuota","Sel.","CLV medio","Aciertos","ROI"],r2);
    return h;
  }
  var r0=window.resultados;
  if(typeof r0==="function"){
    window.resultados=resultados=function(){
      var h=r0();
      try{
        if(!adm())return h;
        if(((window.ES&&ES.sec)||"sel")!=="sel")return h;
        var mk='<h3 class="h3r">Por tramo de probabilidad</h3>',i=h.indexOf(mk);
        if(i<0)return h;
        return h.slice(0,i)+bloque()+h.slice(i);
      }catch(e){return h}
    };
  }
})();
