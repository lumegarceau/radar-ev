// Radar: selector "EV a usar": actual (última lectura) o máximo que ha tenido (el mismo criterio que Resultados).
// Por defecto, en días ya jugados se usa el máximo; en hoy y mañana, el actual.
(function(){
  function g(x){return (x>=0?"+":"")+Math.round(x*100)+" %"}
  function dMad(ms){return new Date(ms).toLocaleDateString("sv-SE",{timeZone:"Europe/Madrid"})}
  var d0=deHist;
  deHist=function(r){
    var o=d0(r),m=r.max||{};
    o.maxc=m.c||0;o.maxb=m.b||"";
    return o;
  };
  var p0=prep;
  prep=function(c){
    var o=p0(c);
    try{
      o.A={best:o.best,ev:o.ev,gap:o.gap,q:o.q};
      o.M=o.A;
      if(o.maxc&&o.prob&&o.maxc>o.best.c+1e-9){
        var mb={b:o.maxb,c:o.maxc,u:link(o.maxb)};
        var q=o.q.slice();
        if(!q.some(function(x){return x.b===o.maxb&&Math.abs(x.c-o.maxc)<1e-9}))q.unshift(mb);
        o.M={best:mb,ev:o.prob*o.maxc-1,gap:q.length>1?q[0].c/q[1].c-1:0,q:q};
        o.pubc=o.best.c; // la línea que se muestra sigue eligiéndose con la última cuota, como en Resultados
      }
    }catch(e){}
    return o;
  };
  var q0=cuotaPub;
  cuotaPub=function(c){return c.pubc!=null?c.pubc:q0(c)};
  function modo(){
    if(S.evb)return S.evb;
    return (S.dia&&S.dia<hoyS())?"max":"act";
  }
  function aplica(c,m){
    var x=(m==="max"&&c.M)?c.M:c.A;
    if(!x)return;
    c.best=x.best;c.ev=x.ev;c.gap=x.gap;c.q=x.q;c._m=(m==="max"&&c.M&&c.M!==c.A);
  }
  var c0=cbody;
  cbody=function(c){
    var h=c0(c);
    try{
      if(c.A&&c.M&&c.M!==c.A){
        if(c._m)h+='<div class="upd">Cuota usada: la máxima que se vio ('+f2(c.best.c)+(c.best.b?' en '+esc(c.best.b):'')+'), igual que en Resultados · EV '+g(c.ev)+'. Última lectura: cuota '+f2(c.A.best.c)+' · EV '+g(c.A.ev)+'.</div>';
        else h+='<div class="upd">'+(c.empez?'EV en la última lectura ':'EV ahora ')+g(c.ev)+' · llegó a '+g(c.M.ev)+' (cuota '+f2(c.M.best.c)+(c.M.best.b?' en '+esc(c.M.best.b):'')+')</div>';
      }
    }catch(e){}
    return h;
  };
  window.s34=function(v){S.evb=v;draw()};
  var r0=radar;
  radar=function(){
    var m=modo();
    S.data.forEach(function(c){aplica(c,m)});
    var h;
    try{h=r0()}finally{S.data.forEach(function(c){aplica(c,"act")})}
    var sel='<label>EV a usar<select onchange="s34(this.value)"><option value="act"'+(m==="act"?" selected":"")+'>Actual (última lectura)</option><option value="max"'+(m==="max"?" selected":"")+'>Máximo que ha tenido</option></select></label>';
    return h.replace(/(<label>EV mínimo \(%\)<input id="fe"[^>]*><\/label>)/,sel+"$1");
  };
})();
// fin
