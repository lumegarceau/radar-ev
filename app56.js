// Errores de cuota › Cuotas atípicas: las diferencias encontradas en StatsHub, con una S al lado del nombre. En Resultados cuentan como un error más.
// Datos: statshub.json (se renueva dos veces al día), con el mismo formato que errores.json.
(function(){
  var B={d:null,carg:false,t:0},RE=/ \[\[S#([^\]]*)\]\]/g;
  var s=document.createElement("style");
  s.textContent=".sh-s{display:inline-flex;align-items:center;justify-content:center;width:19px;height:19px;border-radius:50%;background:#1d4ed8;color:#fff;font-size:11px;font-weight:800;margin-left:4px;vertical-align:middle}"+
  ".sh-v{color:#16a34a}.sh-r{color:#dc2626}.sh-d{font-size:13px;margin:6px 0;line-height:1.55}.sh-d summary{color:var(--mu);font-size:12px;cursor:pointer;padding:4px 0}.sh-d table{border-collapse:collapse;width:100%;font-size:12px}.sh-d th,.sh-d td{text-align:left;padding:3px 6px 3px 0;border-bottom:1px solid var(--line)}.sh-d th{color:var(--mu);font-weight:600}";
  document.head.appendChild(s);
  var ICO='<span class="sh-s" title="Encontrado en StatsHub" aria-label="Encontrado en StatsHub">S</span>';
  function marca(k){return " [[S#"+k+"]]"}
  function carga(){
    if(B.carg||(B.d&&Date.now()-B.t<300000))return;B.carg=true;
    fetch("statshub.json?t="+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()}).catch(function(){return B.d||{sel:{}}})
      .then(function(j){B.d=j;B.t=Date.now();B.carg=false;if(S.tab==="errores"||S.tab==="resultados")draw()});
  }
  function copia(k){var x=B.d.sel[k];return Object.assign({},x,{suceso:x.suceso+marca(k),deSH:true})}
  // Resultados: las de StatsHub cuentan junto a las del radar; si el radar publicó la misma, cuenta la suya y solo se añade la S
  function junta(){
    var d=Object.assign({},ER.data.sel);
    Object.keys(B.d.sel).forEach(function(k){
      var r=d[k];
      d[k]=r&&r.auto&&r.auto.ok?Object.assign({},r,{sh:B.d.sel[k].sh||true,suceso:r.suceso+marca(k)}):copia(k);
    });
    return d;
  }
  // Cuotas atípicas: solo las de StatsHub que siguen cumpliendo el filtro (o que ya han empezado)
  function atipicas(){
    var d={};
    Object.keys(B.d.sel).forEach(function(k){var r=B.d.sel[k];if(!r.filtro||Date.parse(r.inicio)<=Date.now())d[k]=copia(k)});
    return d;
  }
  // Errores fuera radar: sin las que ya están en Cuotas atípicas (con auto vacío no sale ni como publicada ni como descarte)
  function sinAtipicas(){
    var d=Object.assign({},ER.data.sel);
    Object.keys(atipicas()).forEach(function(k){if(d[k])d[k]=Object.assign({},d[k],{auto:null})});
    return d;
  }
  // pinta una pantalla con otra lista de datos y deja todo como estaba
  function con(sel,f){
    var a=ER.data;ER.data=Object.assign({},a,{sel:sel});
    try{return pinta(f())}finally{ER.data=a}
  }
  var POS={GK:"portero",CB:"central",LCB:"central izquierdo",RCB:"central derecho",LB:"lateral izquierdo",RB:"lateral derecho",LWB:"carrilero izquierdo",RWB:"carrilero derecho",CDM:"mediocentro defensivo",LCDM:"mediocentro defensivo izquierdo",RCDM:"mediocentro defensivo derecho",CM:"mediocentro",LCM:"mediocentro izquierdo",RCM:"mediocentro derecho",CAM:"mediapunta",LM:"interior izquierdo",RM:"interior derecho",LW:"extremo izquierdo",RW:"extremo derecho",LF:"delantero izquierdo",RF:"delantero derecho",ST:"delantero centro",CF:"delantero centro"};
  function f2(x){return Number(x).toFixed(2).replace(".",",")}
  function uno(a){return '<b>'+esc(a[0])+'</b>'+(a[1]?' (supersub <b>'+esc(a[1])+'</b>)':'')}
  function detalle(r){
    var h=r&&r.sh;if(!h||!h.temp)return '';
    var en=h.donde==="casa"?"En casa":"Fuera",q=h.h2h||{},l=[];
    l.push('Temporada: '+uno(h.temp));
    l.push(en+' esta temporada: '+uno(h.sede));
    l.push('Últimos 10: '+uno(h.l10));
    // aviso (no filtro): acierto en los últimos 15 frente al porcentaje implícito de la cuota de ahora
    if(h.l15&&r.ultima&&r.ultima.c){var c15=h.l15[0].split("/"),p15=Math.round(100*c15[0]/c15[1]),imp=Math.round(100/r.ultima.c),mg=p15-imp,ant=Math.max(0,c15[1]-h.temp[0].split("/")[1]);
      l.push('Últimos '+esc(c15[1])+': '+uno(h.l15)+', '+p15+' % · implícito de la cuota '+imp+' % · margen <b class="'+(mg>=15?'sh-v':mg<0&&!ant?'sh-r':'')+'">'+(mg>0?'+':mg<0?'−':'')+Math.abs(mg)+'</b>'+(ant?' ('+ant+(ant===1?' partido es':' partidos son')+' de antes de esta temporada)':''))}
    if(q.riv)l.push('H2H '+esc(q.riv)+': '+(q.sede&&q.sede.length?(h.donde==="casa"?'en casa ':'fuera ')+'<b>'+q.sede.join("-")+'</b>':q.todos&&q.todos.length?'<b>'+q.todos.join("-")+'</b>':'sin partidos de titular'));
    var t=[];
    function fila(n,a){if(a)t.push('<tr><td>'+esc(n)+'</td><td>'+esc(a[0])+'</td><td>'+esc(a[1]||"–")+'</td></tr>')}
    fila("Últimos 20",h.l20);fila("Últimos 40",h.l40);
    if(h.l100)fila("Últimos "+String(h.l100[0]).split("/")[1],h.l100);
    function n3(p,a){if(a)fila(p+a[0],a.slice(1))}
    n3("En ",h.club);n3("Antes, en ",h.clubAntes);n3("",h.compe);if(h.puesto)n3("De ",[POS[h.puesto[0]]||h.puesto[0]].concat(h.puesto.slice(1)));
    if(h.sedeTotal)fila(h.sedeTotal[0]==="casa"?"En casa, todas las temporadas":"Fuera, todas las temporadas",h.sedeTotal.slice(1));
    var m=[];
    if(h.ult)m.push('Últimos partidos (primero el más reciente): '+h.ult.join("-"));
    if(h.ultSS)m.push('Con supersub: '+h.ultSS.join("-"));
    if(h.media!=null)m.push('Media de los últimos 10: '+String(h.media).replace(".",",")+(h.mediaSS!=null?' · con supersub '+String(h.mediaSS).replace(".",","):''));
    if(q.sede&&q.sede.length&&q.todos&&q.todos.length>q.sede.length)m.push('H2H en casa y fuera: '+q.todos.join("-"));
    if(h.titular5!=null)m.push('Titular en '+h.titular5+' de los últimos 5 de su equipo'+(h.once==="si"?' · está en el once probable':h.once==="no"?' · no está en el once probable':''));
    if(h.superSubCasa)m.push(h.superSubCasa==="si"?'La mejor cuota es de una casa con supersub en esta liga':'La mejor cuota es de una casa sin supersub en esta liga');
    if(h.dif!=null&&r.ultima)m.push('Cuota media de las casas: '+f2(r.ultima.media)+' · la mejor paga un '+Math.round(h.dif*100)+' % más');
    return '<div class="sh-d">'+l.join('<br>')+'<details><summary>Más datos de StatsHub</summary><table><tr><th>De titular</th><th>Cumple</th><th>Con supersub</th></tr>'+t.join("")+'</table>'+m.join('<br>')+'</details></div>';
  }
  function pinta(h){
    if(typeof h!=="string"||h.indexOf(" [[S#")<0)return h;
    h=h.replace(/ · Como  L10 <b><\/b>/g,"").split('<div class="erc">').map(function(p){
      var m=/ \[\[S#([^\]]*)\]\]/.exec(p),r=m&&ER.data&&ER.data.sel[m[1]],x=r&&detalle(r);
      return x?p.replace(/<div class="pt">Referencia: .*?<\/div>/,function(){return x}):p;
    }).join('<div class="erc">');
    return h.replace(RE,ICO);
  }
  var TXT='<p class="upd">Apuestas de jugador en las que una casa paga al menos un 25 % más que la media de las casas, según StatsHub. Solo salen si la cuota es de 3 o menos, el jugador ha cumplido al menos el 70 % de las veces esta temporada y también en casa o fuera (lo que toque), y ha jugado en el último mes. Se renueva dos veces al día. Una cuota atípica no garantiza ganar dinero: las casas pueden limitar la apuesta, anularla o corregir la cuota.</p>';
  var e0=errores;
  errores=function(){
    var at=ER.sub==="atip",h;
    carga();
    if(!at)h=ER.sub==="fuera"&&ER.data&&ER.data.sel&&B.d&&B.d.sel?con(sinAtipicas(),function(){return e0()}):e0.apply(this,arguments);
    else{
      // misma pantalla que Errores fuera radar, con estos datos
      var lim=ER.limpio;ER.sub="fuera";ER.limpio=true;
      try{h=con(B.d?atipicas():{},function(){return e0()})}finally{ER.sub="atip";ER.limpio=lim}
      h=h.replace("<h2>Errores fuera del radar</h2>","<h2>Cuotas atípicas</h2>")
        .replace(/<div class="erf"><div><label>Reiniciar revisión<\/label>.*?<\/button><\/div><\/div>/,"")
        .replace(/<p class="upd">Errores de cuota que el radar ha detectado.*?<\/p>/,TXT)
        .replace('class="on" onclick="erS(\'fuera\')"','class="" onclick="erS(\'fuera\')"');
      if(!B.d)h=h.replace(/<div class="empty">.*?<\/div>/,'<div class="empty">Cargando...</div>');
    }
    return h.replace(">Errores fuera radar</button>",'>Errores fuera radar</button><button class="'+(at?"on":"")+'" onclick="erS(\'atip\')">Cuotas atípicas</button>');
  };
  var r0=resultados;
  resultados=function(){
    carga();var a=arguments,y=this;
    if(!ER.data||!ER.data.sel||!B.d||!B.d.sel)return r0.apply(y,a);
    return con(junta(),function(){return r0.apply(y,a)});
  };
  try{if(S.data&&S.data.length&&S.tab==="errores")draw()}catch(e){}
})();
