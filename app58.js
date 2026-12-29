// Racha y H2H: la misma probabilidad y el mismo EV que el Radar.
// 1) Si la apuesta está en el Radar: su probabilidad, su cuota y su EV.
// 2) Si no está: la misma cuenta que el Radar. La parte del historial llega calculada en "pr" (probradar.py) y aquí se le aplican
//    la mezcla con las cuotas (rcommon.calibrar) y el ajuste de app49.
// 3) Sin partidos suficientes (pr vacío): sin EV.
// Solo cambia lo que se ve: no toca los archivos ni las rachas ya resueltas.
(function(){
  var IDX=null,DE=null;
  function indice(){
    if(IDX&&DE===S.data)return IDX;
    IDX={};DE=S.data;
    (S.data||[]).forEach(function(c){
      var m=c.mk2;
      if(!m||m.sentido==="under"||m.linea==null||(m.tipo!=="jugador"&&m.tipo!=="equipo"))return;
      IDX[[c.fixture,m.tipo,m.tipo==="jugador"?c.pid:c.tid,m.mercado,m.mas?0:Math.ceil(m.linea)].join("|")]=c;
    });
    return IDX;
  }
  function lg(p){p=Math.min(Math.max(p,0.02),0.98);return Math.log(p/(1-p))}
  function calibra(p,cuotas){   // la misma regla que rcommon.calibrar
    var cs=(cuotas||[]).map(function(q){return q.c}).filter(function(c){return c>1}).sort(function(a,b){return a-b}),n=cs.length;
    if(!n)return null;
    var m=n%2?cs[(n-1)/2]:(cs[n/2-1]+cs[n/2])/2;
    return 1/(1+Math.exp(-(-0.24+0.33*lg(p)+0.52*lg(1/m))));
  }
  function pon(x,ev){
    var p=Math.min(0.98,Math.max(0.02,(1+ev)/x.mejor));   // la misma cuenta que la tarjeta del Radar (app49)
    x.prob=p;x.justa=1/p;x.ev=p*x.mejor-1;x.deRadar=true;
  }
  window.evIgual=function(x){
    try{
      if(!x||x.res||x.p1||x.pruebas)return x;
      var c=indice()[[x.fixture,x.tipo,x.tipo==="jugador"?x.pid:x.tid,x.mercado,x.mas?0:x.n].join("|")],a=c&&(c.A||c);
      if(a&&a.best&&a.best.c>1&&a.ev!=null){
        x.mejor=a.best.c;x.casa=a.best.b;
        x.cuotas=(a.q||c.q||[]).map(function(q){return {b:q.b,c:q.c}});
        pon(x,a.ev);
        return x;
      }
      if(!(x.mejor>1)||!("pr" in x))return x;
      var p0=x.pr==null?null:calibra(x.pr,x.cuotas);
      if(p0==null){x.ev=null;return x}
      var b=window.baseEV({tipo:x.tipo,mercado:x.mercado,sentido:"over",mas:x.mas,linea:x.tipo==="jugador"?x.n:x.n-0.5,media:x.pm,serie:x.ps},p0);
      pon(x,b.p*x.mejor-1-b.aj);
    }catch(e){}
    return x;
  };
  var r0=window.rachasHtml;
  if(typeof r0==="function"){
    window.rachasHtml=rachasHtml=function(){
      try{[RA.data,RA.hoy].forEach(function(d){((d&&d.items)||[]).forEach(window.evIgual)})}catch(e){}
      return r0.apply(this,arguments);
    };
  }
  try{if(S.data&&S.data.length&&S.tab==="rachas")draw()}catch(e){}
})();
