// app43: une errores.json (lo reciente) con errores_hist.json.gz (el histórico comprimido) para que las estadísticas
// de errores de cuota sigan contando todo. No cambia nada más: intercepta la lectura de errores.json.
(function(){
  var f0=window.fetch,H=null,HT=0;
  function histo(){
    if(H&&Date.now()-HT<3600000)return Promise.resolve(H);
    if(typeof DecompressionStream==="undefined")return Promise.resolve({});
    return f0("errores_hist.json.gz?t="+Math.floor(Date.now()/3600000)).then(function(r){
      if(!r.ok||!r.body)return {};
      return new Response(r.body.pipeThrough(new DecompressionStream("gzip"))).json();
    }).catch(function(){return {}}).then(function(h){H=h;HT=Date.now();return h});
  }
  window.fetch=function(u){
    if(typeof u==="string"&&/^errores\.json(\?|$)/.test(u)){
      var a=arguments;
      return f0.apply(this,a).then(function(r){return r.json()}).then(function(main){
        return histo().then(function(h){
          var sel=main.sel||{},k;
          for(k in h)if(!(k in sel))sel[k]=h[k];
          main.sel=sel;
          return {ok:true,status:200,json:function(){return Promise.resolve(main)}};
        });
      });
    }
    return f0.apply(this,arguments);
  };
})();
