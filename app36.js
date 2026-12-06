// Estadística: icono "i" junto a cada título que explica qué es esa clasificación; se quitan los textos explicativos sueltos.
(function(){
  var GRIS="En gris, las filas con menos de 30 resueltas: aún no son fiables.";
  var ORD="Toca el título de una columna para ordenar.";
  var CUOTA="Cuota usada: Máxima es la mejor cuota que llegó a haber, Primera es la primera que vio el radar y Última es la última lectura.";
  var M={
    "sel|Resultados":"Resumen de las selecciones del radar que ya se han jugado, con el periodo y la cuota que elijas arriba.\nSolo se mide la regla v1 (desde el 23/11). Lo anterior (v0) está guardado aparte y no cuenta.\nLos filtros cambian el resumen, las ligas, el valor, los errores de cuota y los días. Se cuentan las líneas publicadas en los partidos (la más cercana a 1,83) y las que salieron en los Top 5 del día.\nAcierto = ganadas / (ganadas + perdidas); las nulas no cuentan. El beneficio se mide en unidades (1 por selección a la cuota elegida) y el ROI es el beneficio entre las selecciones resueltas.\n"+CUOTA+"\nCon «Ver lista» puedes ver una a una las selecciones que se cuentan.",
    "sel|Rendimiento de los Top 5":"Resultados de las dos listas diarias de cinco selecciones: el Top 5 por probabilidad y el Top 5 por EV.\nGlobal = las dos listas juntas: 10 selecciones por día. Pte. = pendientes de jugar o a revisar.\nEl día de hoy es provisional: el Top 5 se recalcula con cada pasada del radar.\nEstos datos no dependen de los filtros de más abajo.",
    "sel|Top 5 por día":"Beneficio de cada lista, el Top 5 por probabilidad y el Top 5 por EV, en cada día.",
    "sel|Calibración (todas las resueltas)":"Compara la probabilidad que estima el modelo con lo que ocurre de verdad.\nEstimado = probabilidad media estimada en ese tramo. Real = ganadas / (ganadas + perdidas).\nSi Estimado y Real se parecen, el modelo está bien calibrado. Con menos de 10 resueltas en un tramo el dato aún no es fiable (sale en gris).\nIncluye todas las resueltas, sin los filtros de arriba.",
    "sel|Por liga":"Resultados agrupados por liga.\n"+GRIS+"\n"+ORD,
    "sel|Dónde está el valor":"Desglose de los resultados por EV, probabilidad, cuota, tipo y mercado, para ver en qué tramos hay realmente valor.\nSolo selecciones resueltas. "+GRIS+"\n"+ORD,
    "sel|Por tramo de EV":"Agrupa las selecciones según el EV que tenían con la cuota elegida arriba.",
    "sel|Por tramo de probabilidad":"Agrupa las selecciones según la probabilidad estimada por el modelo.",
    "sel|Por tramo de cuota":"Agrupa las selecciones según la cuota usada en el balance.",
    "sel|Por tipo":"Agrupa por tipo de selección: equipo más o menos, total del partido más o menos, o jugador.",
    "sel|Por mercado":"Agrupa por tipo de selección y mercado (córners, tarjetas, remates, etc.).",
    "sel|Errores de cuota":"Compara las selecciones donde la mejor cuota superó en más de un 25 % a la segunda con el resto.\nCon pocas resueltas el dato aún no es fiable.",
    "sel|Por día":"Resultado de cada día. Solo aparece con periodos largos (semana, mes, año y todo).",
    "sel|Clasificación por casas":"Casa que daba la mejor cuota en cada selección publicada. Sigue el periodo y la cuota elegidos arriba.\n"+GRIS+"\n"+ORD,
    "err|Errores de cuota":"Estadísticas de los errores publicados en Errores de cuota › Errores fuera del radar (selección automática). Se cuentan solo desde el 21/11, cuando empezó la revisión actual.\nSon aparte de las estadísticas de selecciones y de los Top 5.\nSe cuenta 1 unidad por error a la cuota elegida.\n"+CUOTA,
    "err|Clasificación por casas (quién da la cuota más alta)":"Casa que daba la cuota más alta en cada error de cuota.\n"+GRIS+"\n"+ORD,
    "err|Por tramo de cuota":"Agrupa los errores según su cuota.",
    "err|Por mercado":"Agrupa los errores por tipo de selección y mercado.",
    "err|Por tipo":"Agrupa los errores en jugador, equipo y total del partido.",
    "err|Últimos errores":"Los últimos errores de cuota publicados, con su cuota, EV, casa y resultado.",
    "rem|Remates":"Errores de cuota de remates (los remates a puerta no entran) publicados en Errores › fuera del radar.\nSe cuenta 1 unidad por error a la cuota elegida.\nSirve para ver si son reales y se pueden seguir antes de publicarlos.\n"+CUOTA,
    "rem|¿Y si hubieras cogido otra cuota?":"Las mismas apuestas con la cuota máxima, la primera que vio el radar, la última antes de corregirse y la última que se vio antes del partido (solo las que tienen dato de cierre).\n"+ORD,
    "rem|¿Son seguibles?":"Si el error seguía a la misma cuota casi siempre, es más fácil apostarlo.\nUn CLV positivo (tu cuota por encima del cierre del resto) indica ventaja real aunque este periodo haya salido peor.",
    "rem|Por EV":"Agrupa los errores de remates según su EV.\n"+ORD,
    "rem|Por tramo de cuota":"Agrupa los errores de remates según su cuota.",
    "rem|Por casa que da el error":"Casa que daba la cuota del error.",
    "rem|Últimos errores de remates":"Los últimos errores de remates, con su cuota, cierre, EV y resultado."
  };
  var QUITAR=["Solo se mide la regla v1","Los filtros cambian el resumen","Global = las dos listas","Real = ganadas","En gris, menos de 30 resueltas","Solo selecciones resueltas","Selecciones donde la mejor cuota superó","Casa que daba la mejor cuota","Estadísticas de los errores publicados","Errores de cuota de remates (los remates a puerta","Mismas apuestas con la cuota máxima","Si el error seguía a la misma cuota"];
  var ABIERTOS={};
  var st=document.createElement("style");
  st.textContent=".inf{display:inline-flex;align-items:center;justify-content:center;width:20px;height:20px;margin-left:8px;border-radius:50%;border:1.5px solid var(--mu,#6b7280);background:transparent;color:var(--mu,#6b7280);font:700 12px/1 Georgia,serif;font-style:italic;cursor:pointer;vertical-align:middle;padding:0}.inf.on{background:var(--mu,#6b7280);color:#fff}.infp{background:var(--card,#fff);border:1px solid var(--line,#dde3ea);border-radius:10px;padding:10px 12px;margin:6px 0 10px;font-size:13px;font-weight:400;line-height:1.45;color:var(--tx,#111)}.infp p{margin:0 0 6px}.infp p:last-child{margin:0}";
  document.head.appendChild(st);
  function sec(){var s=(typeof ES!=="undefined"&&ES.sec)||"sel";return s==="err"||s==="rem"?s:"sel"}
  function post(){
    if(S.tab!=="resultados")return;
    var s=sec(),root=document.querySelector("main")||document.body;
    var qs=root.querySelectorAll(".upd");
    Array.prototype.forEach.call(qs,function(e){
      var t=e.textContent.trim();
      for(var i=0;i<QUITAR.length;i++)if(t.indexOf(QUITAR[i])===0){e.parentNode.removeChild(e);return}
    });
    Array.prototype.forEach.call(root.querySelectorAll("h2,h3"),function(h){
      if(h.getAttribute("data-i"))return;
      var t=h.textContent.trim(),k=s+"|"+t;
      if(!M[k])return;
      h.setAttribute("data-i","1");
      var b=document.createElement("button");
      b.type="button";b.className="inf"+(ABIERTOS[k]?" on":"");b.setAttribute("aria-label","Qué es esto: "+t);b.textContent="i";
      b.onclick=function(){
        ABIERTOS[k]=!ABIERTOS[k];
        var p=h.nextSibling;
        if(p&&p.className==="infp"){p.parentNode.removeChild(p)}
        b.className="inf"+(ABIERTOS[k]?" on":"");
        if(ABIERTOS[k])h.parentNode.insertBefore(panel(k),h.nextSibling);
      };
      h.appendChild(b);
      if(ABIERTOS[k])h.parentNode.insertBefore(panel(k),h.nextSibling);
    });
  }
  function panel(k){
    var d=document.createElement("div");d.className="infp";
    d.innerHTML=M[k].split("\n").map(function(x){return "<p>"+esc(x)+"</p>"}).join("");
    return d;
  }
  var d0=draw;
  draw=function(){var r=d0.apply(this,arguments);try{post()}catch(e){}return r};
  post();
})();
// fin
