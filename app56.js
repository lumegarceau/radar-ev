// Errores de cuota: las diferencias encontradas en StatsHub salen como un error más, con una S al lado del nombre.
// Datos: statshub.json (se renueva una vez al día), con el mismo formato que errores.json.
(function(){
  var B={d:null,carg:false,t:0},M=" [[S]]";
  var s=document.createElement("style");
  s.textContent=".sh-s{display:inline-flex;align-items:center;justify-content:center;width:19px;height:19px;border-radius:50%;background:#1d4ed8;color:#fff;font-size:11px;font-weight:800;margin-left:4px;vertical-align:middle}";
  document.head.appendChild(s);
  var ICO='<span class="sh-s" title="Encontrado en StatsHub" aria-label="Encontrado en StatsHub">S</span>';
  function carga(){
    if(B.carg||(B.d&&Date.now()-B.t<300000))return;B.carg=true;
    fetch("statshub.json?t="+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()}).catch(function(){return B.d||{sel:{}}})
      .then(function(j){B.d=j;B.t=Date.now();B.carg=false;if(S.tab==="errores"||S.tab==="resultados")draw()});
  }
  function junta(){
    carga();
    var d=ER.data&&ER.data.sel,o=B.d&&B.d.sel;
    if(!d||!o)return;
    Object.keys(o).forEach(function(k){
      var r=d[k];
      if(r&&r.sh)return;
      // si el radar ya lo tiene publicado se queda su tarjeta y solo se añade la S
      if(r&&r.auto&&r.auto.ok){r.sh=true;r.suceso+=M;return}
      d[k]=Object.assign({},o[k],{suceso:o[k].suceso+M});
    });
  }
  function pinta(h){
    if(typeof h!=="string"||h.indexOf(M)<0)return h;
    return h.replace(/ · Como  L10 <b><\/b>/g,"").split(M).join(ICO);   // StatsHub no da local/visitante por separado
  }
  var e0=errores;
  errores=function(){junta();return pinta(e0.apply(this,arguments))};
  var r0=resultados;
  resultados=function(){junta();return pinta(r0.apply(this,arguments))};
  try{if(S.data&&S.data.length&&S.tab==="errores")draw()}catch(e){}
})();
