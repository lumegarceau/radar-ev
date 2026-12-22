// Rachas, H2H, Rachas + H2H y Mayor nº: sin EV para los usuarios (solo el administrador lo ve, para seguir validando).
// Lo que interesa en esta pestaña son las rachas, y el EV de aquí no está validado como el del Radar.
// Además, el orden por defecto pasa a ser por racha.
(function(){
  function adm(){return !!(window.CUENTA&&CUENTA.admin)}
  function quita(h){
    return String(h)
      // bloque «EV + cuota estimada» de la ficha: se queda solo la cuota estimada
      .replace(/<div class="n-e"><u>EV<\/u><i class="[^"]*">[^<]*<\/i><span>Cuota estimada ([^<]*)<\/span><\/div>/g,'<div class="n-e"><u>Cuota</u><i>$1</i><span>Justa estimada</span></div>')
      // botón de orden «EV» y filtros de EV
      .replace(/<button[^>]*onclick="raSet\.bind\(null,'(?:ord|hord|cord)'\)\('ev'\)"[^>]*>EV<\/button>/g,"")
      .replace(/<label>EV m[^<]*<input[^>]*><\/label>/g,"")
      // Resultados de Rachas: tabla «Por EV» y EV de cada fila
      .replace(/<div class="ra-l">Por EV<\/div><table class="rs-t">[\s\S]*?<\/table>/g,"")
      .replace(/ · EV \+?-?\d+%/g,"")
      // Mayor nº
      .replace(/<em class="mr-e[^"]*">[^<]*<\/em>/g,"")
      // textos
      .replace("Solo se guardan las rachas con EV positivo en el momento de publicarse y se cuentan con","Se cuentan con")
      .replace(" y tienen EV positivo","")
      .replace("; el EV usa esa estimación, así que tómalo con cautela.",".")
      .replace("La probabilidad y el EV son los de Rachas;","La probabilidad es la de Rachas;");
  }
  // orden por defecto: racha (si nadie lo ha cambiado)
  try{
    if(window.RA){
      if(RA.ord==="prob")RA.ord="racha";
      if(RA.hord==="prob")RA.hord="racha";
      if(RA.cord==="prob")RA.cord="racha";
    }
  }catch(e){}
  var r0=window.rachasHtml;
  if(typeof r0==="function"){
    window.rachasHtml=rachasHtml=function(){
      if(!adm()&&window.RA){
        // un EV elegido antes (por ejemplo siendo admin) no debe quedar activo
        ["ord","hord","cord"].forEach(function(k){if(RA[k]==="ev")RA[k]="racha"});
        RA.emin=RA.emax=RA.hemin=RA.cemin="";
      }
      var h=r0.apply(this,arguments);
      return adm()?h:quita(h);
    };
  }
})();
