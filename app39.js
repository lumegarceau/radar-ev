// Etiqueta "Muestra corta": selecciones de jugadores con 10-13 partidos de referencia (acierto >= 85 %).
(function(){
  var dh=deHist;
  deHist=function(r){var o=dh(r);o.corta=r.corta?1:0;return o};
  var cb=cbody;
  cbody=function(c){
    var h=cb(c);
    if(!c||!c.corta)return h;
    var n=(String(c.l20||"").split("/")[1])||"";
    return '<div class="corta39">Muestra corta'+(n?' ('+esc(n)+' partidos de referencia)':'')+': pocos partidos, pero con un acierto muy alto. La probabilidad se calcula con más prudencia.</div>'+h;
  };
  var st=document.createElement("style");
  st.textContent=".corta39{display:inline-block;margin:0 0 8px;font-size:12px;line-height:1.35;font-weight:600;color:#92400e;background:#fef3c7;border:1px solid #fcd34d;border-radius:8px;padding:5px 9px}";
  document.head.appendChild(st);
})();
