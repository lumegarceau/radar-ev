// Rachas: misma regla de probabilidad que el Radar (v1) para que los números sean coherentes entre pestañas.
//   logit(p) = -0,24 + 0,33·logit(p_modelo) + 0,52·logit(1/cuota mediana)      (la de rcommon.py, sin reajustar)
// Con las ~3.000 rachas resueltas (1–21 dic) mejora el error (Brier 0,1931 → 0,1879) y desinfla el EV
// (antes un EV mostrado de +42 % acababa en +4 %). Se aplica al mostrar; los archivos no se tocan.
// Pestaña Racha → Resultados (solo administrador): tabla de comprobación con rachas_archivo.json.
(function(){
  function adm(){return !!(window.CUENTA&&CUENTA.admin)}
  function lg(p){p=Math.min(Math.max(p,0.02),0.98);return Math.log(p/(1-p))}
  function cal(x){
    try{
      if(!x||x._po!=null||!(x.prob>0)||!(x.mejor>1)||!x.cuotas||!x.cuotas.length)return;
      var cs=x.cuotas.map(function(q){return q.c}).filter(function(c){return c>1}).sort(function(a,b){return a-b});
      if(!cs.length)return;
      var n=cs.length,m=n%2?cs[(n-1)/2]:(cs[n/2-1]+cs[n/2])/2;
      var p=1/(1+Math.exp(-(-0.24+0.33*lg(x.prob)+0.52*lg(1/m))));
      x._po=x.prob;x._evo=x.ev;
      x.prob=p;x.justa=1/p;x.ev=p*x.mejor-1;
    }catch(e){}
  }
  window.rachaCal=cal;
  // los datos de Rachas se corrigen al descargarlos (todas las vistas que los usan reciben ya el valor calibrado)
  var f0=window.fetch;
  var RE=/(^|\/)rachas(_ayer|_hoy)?\.json(\?|$)/;
  window.fetch=function(u){
    var p=f0.apply(this,arguments);
    try{
      var s=typeof u==="string"?u:(u&&u.url)||"";
      if(RE.test(s))return p.then(function(r){
        if(!r||!r.ok)return r;
        return r.clone().json().then(function(j){
          (j&&j.items||[]).forEach(cal);
          return new Response(JSON.stringify(j),{status:r.status,statusText:r.statusText,headers:{"Content-Type":"application/json"}});
        }).catch(function(){return r});
      });
    }catch(e){}
    return p;
  };

  // ---- comprobación (solo administrador) ----
  var AD={d:null,carg:false,err:false};
  var N=["negativo","0 a 5 %","5 a 10 %","10 a 20 %","20 % o más"],CT=[0,5,10,20];
  function tr(v){for(var i=0;i<CT.length;i++)if(v<CT[i])return N[i];return N[CT.length]}
  function sg(x){return (x>=0?"+":"")+Math.round(x)+" %"}
  function filas(L,campo,desde){
    var G={};N.forEach(function(n){G[n]={n:0,b:0,e:0}});
    L.forEach(function(x){
      if(desde&&!(x.dia>=desde))return;
      var e=campo(x)*100,g=G[tr(e)];
      g.n++;g.e+=e;g.b+=x.res.estado==="acierto"?x.mejor-1:-1;
    });
    return N.map(function(n){
      var g=G[n],c=g.n<30?' style="color:var(--mu)"':"";
      return '<tr><td'+c+'>'+n+'</td><td'+c+'>'+g.n+'</td><td'+c+'>'+(g.n?sg(g.e/g.n):"-")+'</td><td'+c+'>'+(g.n?sg(g.b*100/g.n):"-")+'</td></tr>';
    }).join("");
  }
  function brier(L,f){var s=0;L.forEach(function(x){var y=x.res.estado==="acierto"?1:0,d=f(x)-y;s+=d*d});return (s/L.length).toFixed(4).replace(".",",")}
  function tabla(tit,rows){
    return '<div class="ra-l">'+tit+'</div><table class="rs-t"><tr><th>EV</th><th>Apuestas</th><th>EV esperado</th><th>ROI real</th></tr>'+rows+'</table>';
  }
  function bloque(){
    var h='<div class="ra-l" style="margin-top:18px">Comprobación de la calibración <span class="bd">solo admin</span></div>';
    if(AD.err)return h+'<p class="ra-nt">No se pudo cargar rachas_archivo.json.</p>';
    if(!AD.d){
      if(!AD.carg)return h+'<p class="ra-nt">Compara el EV de las rachas antes y después de la regla v1 con todas las resueltas. Descarga unos 4 MB.</p><button type="button" class="ra-mas" onclick="raAdmCal()">Calcular</button>';
      return h+'<p class="ra-nt">Cargando…</p>';
    }
    var L=AD.d;
    if(!L.length)return h+'<p class="ra-nt">Sin rachas resueltas.</p>';
    var DES="2026-12-22";
    h+='<p class="ra-nt">'+L.length+' rachas resueltas (acierto o fallo) con cuotas guardadas. Error (Brier, menos es mejor): original '+brier(L,function(x){return x._p0})+' · v1 '+brier(L,function(x){return x.prob})+'.</p>';
    h+=tabla("Antes (EV original)",filas(L,function(x){return x._e0}));
    h+=tabla("Ahora (EV con la regla v1)",filas(L,function(x){return x.ev}));
    h+=tabla("Prueba limpia desde el 22/12 (EV con la regla v1)",filas(L,function(x){return x.ev},DES));
    return h;
  }
  window.raAdmCal=function(){
    AD.carg=true;draw();
    f0.call(window,"rachas_archivo.json?t="+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(j){
      var L=[];
      Object.keys(j||{}).forEach(function(k){
        var x=j[k];
        if(!x||!x.res||(x.res.estado!=="acierto"&&x.res.estado!=="fallo")||!(x.mejor>1)||!(x.prob>0)||!x.cuotas||!x.cuotas.length)return;
        x._p0=x.prob;x._e0=x.ev!=null?x.ev:x.prob*x.mejor-1;
        cal(x);
        L.push(x);
      });
      AD.d=L;AD.carg=false;draw();
    }).catch(function(){AD.err=true;AD.carg=false;draw()});
  };
  var r0=window.rachasHtml;
  if(typeof r0==="function"){
    window.rachasHtml=rachasHtml=function(){
      var h=r0.apply(this,arguments);
      try{if(adm()&&window.RA&&RA.sub==="res"&&(!RA.vista||RA.vista==="rachas"))h+=bloque()}catch(e){}
      return h;
    };
  }
})();
