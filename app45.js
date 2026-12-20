// Rachas › Mayor nº (público): veces que un equipo ha tenido MÁS corners/faltas/tarjetas/fueras de juego que su rival.
// Datos: masrival.json (lo genera masrival.py). Sin cuotas todavía.
(function(){
  var M={d:null,carg:false,t:0};
  RA.mdia="todos";RA.mmk="corners";
  var NOMS={corners:"Córners",fouls:"Faltas",cards:"Tarjetas",offsides:"Fueras de juego"};
  function E(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
  function pc(x){return Math.round(x*100)+" %"}
  function n2(x){return Number(x).toFixed(2).replace(".",",")}
  function n1(x){return x==null?"-":String(x).replace(".",",")}
  function carga(){
    if(M.carg||(M.d&&Date.now()-M.t<300000))return;M.carg=true;
    fetch("masrival.json?t="+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()}).catch(function(){return {items:[],vacio:true}})
      .then(function(j){M.d=j;M.t=Date.now();M.carg=false;if(S.tab==="rachas"&&RA.vista==="mas")draw()});
  }
  function dia(ts){var d=new Date(ts*1000),p=function(n){return (n<10?"0":"")+n};return d.getFullYear()+"-"+p(d.getMonth()+1)+"-"+p(d.getDate())}
  function lado(r,eq){
    var t=r.total,c=r.cond;
    return '<div class="mr-l"><b>'+E(eq)+'</b><span>Más que el rival: <b>'+t.mas+'/'+t.n+'</b> en total · <b>'+c.mas+'/'+c.n+'</b> como '+r.condTxt+'</span>'+
      '<span>Promedio '+n1(t.pro)+' a favor · '+n1(t.contra)+' en contra ('+r.condTxt+': '+n1(c.pro)+' · '+n1(c.contra)+')</span></div>';
  }
  function ficha(x){
    var h2=x.h2h?'<div class="mr-h">H2H (últimos '+x.h2h.n+'): '+E(x.local)+' más <b>'+x.h2h.mas+'</b> · igual '+x.h2h.igual+' · '+E(x.visitante)+' más <b>'+x.h2h.menos+'</b></div>':"";
    function cu(k,i){
      var q=x.cuotas&&x.cuotas[k];if(!q)return "";
      var best=null;Object.keys(q).forEach(function(c){if(!best||q[c]>best[1])best=[c,q[c]]});
      if(!best)return "";
      var ev=x.p[i]*best[1]-1,ord=Object.keys(q).sort(function(a,b){return q[b]-q[a]}).slice(0,4).map(function(c){return E(c)+" "+n2(q[c])}).join(" · ");
      return '<em class="mr-c">'+n2(best[1])+' '+E(best[0])+'</em><em class="mr-e '+(ev>=0?"pos":"neg")+'">EV '+(ev>=0?"+":"")+Math.round(ev*100)+' %</em><em class="mr-o">'+ord+'</em>';
    }
    return '<div class="mr-f"><div class="mr-t"><b>'+E(x.local)+' - '+E(x.visitante)+'</b><small>'+E(x.liga)+' · '+E(x.hora)+'</small></div>'+
      '<div class="mr-p"><div><span>Gana '+E(x.local)+'</span><b>'+pc(x.p[0])+'</b>'+cu("home",0)+'</div><div><span>Igualan</span><b>'+pc(x.p[1])+'</b>'+cu("draw",1)+'</div><div><span>Gana '+E(x.visitante)+'</span><b>'+pc(x.p[2])+'</b>'+cu("away",2)+'</div></div>'+
      lado(x.local_r,x.local)+lado(x.visit_r,x.visitante)+h2+'</div>';
  }
  var st=document.createElement("style");
  st.textContent=".mr-f{border:1px solid var(--line,#dde3ea);border-radius:12px;padding:10px 12px;margin:10px 0;background:var(--card,#fff)}.mr-t b{display:block;font-size:15px}.mr-t small,.mr-l span,.mr-h{color:var(--mu,#6b7280);font-size:12px}"+
    ".mr-p{display:flex;gap:6px;margin:8px 0}.mr-p>div{flex:1;border:1px solid var(--line,#dde3ea);border-radius:8px;padding:6px 4px;text-align:center}.mr-p span{display:block;font-size:11px;color:var(--mu,#6b7280)}.mr-p b{font-size:17px}"+
    ".mr-p em{display:block;font-style:normal;font-size:11px;margin-top:2px}.mr-p .mr-c{font-weight:700;font-size:13px}.mr-p .pos{color:#15803d;font-weight:700}.mr-p .neg{color:#b91c1c}.mr-p .mr-o{color:var(--mu,#6b7280)}.mr-l{margin-top:6px}.mr-l>b{display:block;font-size:13px}.mr-l span{display:block}.mr-h{margin-top:8px}";
  document.head.appendChild(st);
  function vista(h){
    var X=window.RAX;carga();
    if(!M.d)return h+'<div class="empty">Cargando…</div>';
    var ahora=Date.now()/1000,L=(M.d.items||[]).filter(function(x){return x.ts>ahora});
    h+='<p class="ra-nt">Mayor número: cuántas veces cada equipo ha tenido más córners, faltas, tarjetas o fueras de juego que su rival, en total y como local/visitante, con sus promedios y el H2H. La probabilidad es una estimación sin calibrar, solo con estadística; las cuotas de más córners (1X2 de córners) salen cuando las casas lo ofrecen; el EV usa esa estimación, así que tómalo con cautela.'+(M.d.updated_at?' Actualizado '+E(M.d.updated_at)+'.':'')+'</p>';
    if(!L.length)return h+'<div class="empty">'+(M.d.vacio?'Todavía no hay datos. Aparecerán tras la próxima ejecución del radar.':'Ahora mismo no hay partidos con datos suficientes.')+'</div>';
    var dias=[];L.forEach(function(x){var d=dia(x.ts);if(dias.indexOf(d)<0)dias.push(d)});dias.sort();
    h+='<div class="ra-l">Mercado</div>'+X.chips(Object.keys(NOMS).map(function(k){return [k,NOMS[k]]}),RA.mmk,"raSet.bind(null,'mmk')");
    h+='<div class="ra-l">Día</div>'+X.chips([["todos","Todos"]].concat(dias.map(function(d){return [d,X.diaL(d)]})),RA.mdia,"raSet.bind(null,'mdia')");
    var F=L.filter(function(x){return x.mercado===RA.mmk&&(RA.mdia==="todos"||dia(x.ts)===RA.mdia)}).sort(function(a,b){return a.ts-b.ts});
    h+='<div class="ra-l">'+F.length+(F.length==1?' partido':' partidos')+'</div>';
    if(!F.length)return h+'<div class="empty">Ninguno con estos filtros.</div>';
    return h+F.slice(0,RA.max||60).map(ficha).join("");
  }
  var r0=window.rachasHtml;
  window.rachasHtml=function(){
    if(RA.vista!=="mas")return r0();
    var X=window.RAX;
    var sel=X.chips([["rachas","Rachas"],["h2h","H2H"],["mas","Mayor nº"]],RA.vista,"raSet.bind(null,'vista')");
    return vista('<h2>Rachas</h2>'+sel);
  };
  setInterval(function(){if(S.tab==="rachas"&&RA.vista==="mas"&&Date.now()-M.t>300000)carga()},60000);
})();
