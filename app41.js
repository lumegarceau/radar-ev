/* app41: boton "¿Sale de titular?" en los sucesos de jugador (casas que NO anulan si no es titular) */
(function(){
  var ANULAN=["bet365","kambi","leovegas","paf","yosports","speedybet","enracha"];
  function norm(b){return String(b||"").toLowerCase().replace(/[^a-z0-9]/g,"")}
  function anula(b){var n=norm(b);return ANULAN.some(function(a){return n.indexOf(a)>=0})}
  function e2(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
  function nivel(p){return p>=85?"Muy probable":p>=65?"Probable":p>=40?"Dudoso":"Poco probable"}
  var k0=window.k2cuotas;
  if(typeof k0!=="function")return;
  k2cuotas=function(c){
    var h=k0(c);
    try{
      if(c&&c.tipo==="jugador"&&c.q){
        var no=c.q.filter(function(o){return o.b&&!anula(o.b)}).map(function(o){return o.b});
        if(no.length){
          var m=/^(.*?)\s+\d+(?:[.,]\d+)?\+/.exec(c.suceso||""),nom=m?m[1]:(c.suceso||"");
          var q="Según la prensa local y deportiva, ¿qué porcentaje de probabilidad hay de que "+nom+" ("+c.equipo+") sea titular en el partido "+c.local+" - "+c.visitante+" ("+(c.liga||"")+", "+(c.hora||"")+")? "+
            "Busca alineaciones probables, lesiones, sanciones, rotaciones y declaraciones del entrenador en medios locales y deportivos. "+
            "Responde primero con un porcentaje y después con 2 o 3 líneas explicando por qué y qué fuentes has usado. Si no hay información, dilo.";
          h+='<a class="bkb" style="margin-top:8px;display:block;text-align:center" target="_blank" rel="noopener" href="https://claude.ai/new?q='+encodeURIComponent(q)+'"><b>¿Será titular? Consultar prensa local con Claude</b></a>'+
            '<div class="k2f" style="margin-top:6px">Se abre Claude con la pregunta ya escrita (si no se envía sola, pulsa enviar). Estas casas <b>no anulan</b> si no sale de titular: '+no.map(e2).join(", ")+'.'+
            (c.duda?' Ojo: figura en bajas/dudas ('+e2(c.duda)+').':'')+
            (c.tit!=null?' Referencia por historial: titular en '+e2(c.titd||"")+' ('+c.tit+'%).':'')+'</div>';
        }
      }
    }catch(e){}
    return h;
  };
})();
