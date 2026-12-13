/* app41: boton "¿Titular?" (abre Claude con la pregunta hecha) en los sucesos de jugador */
(function(){
  var ANULAN=["bet365","kambi","leovegas","paf","yosports","speedybet","enracha"]; // casas que anulan si no es titular
  function norm(b){return String(b||"").toLowerCase().replace(/[^a-z0-9]/g,"")}
  function anula(b){var n=norm(b);return ANULAN.some(function(a){return n.indexOf(a)>=0})}
  function e2(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
  var INFO="Se abre Claude con la pregunta ya escrita: la probabilidad de que el jugador sea titular según la prensa local y deportiva.\nSi la pregunta no se envía sola, pulsa enviar. Necesitas una cuenta de Claude (vale la gratuita).\nEs una consulta orientativa y puede equivocarse: no es una recomendación de apuesta.";
  var TT={};   // porcentajes guardados por el administrador: clave -> {p,t}
  function adm(){return !!(window.CUENTA&&CUENTA.admin)}
  function db(){try{return window.firebase&&firebase.apps&&firebase.apps.length?firebase.firestore():null}catch(e){return null}}
  function clave(c){return "tt|"+c.fixture+"|"+(c.pid!=null?c.pid:String(c.suceso||"").toLowerCase().replace(/[^a-z0-9]/g,""))}
  function fh(t){var d=new Date(t),p=function(n){return (n<10?"0":"")+n};return p(d.getDate())+"/"+p(d.getMonth()+1)+" "+p(d.getHours())+":"+p(d.getMinutes())}
  function cargaTT(){
    var d=db();if(!d)return false;
    d.collection("config").doc("errores").get().then(function(x){
      var t=(x.exists?x.data():{}).tit||{},n=JSON.stringify(t)!==JSON.stringify(TT);
      TT=t;if(n&&window.S&&S.data&&S.data.length)draw();
    }).catch(function(){});
    return true;
  }
  var ints=0;
  (function espera(){
    if(cargaTT()){setInterval(cargaTT,180000);return}
    if(++ints<60)setTimeout(espera,1000);
  })();
  function toast(t,mal){
    var e=document.getElementById("tst41");
    if(!e){e=document.createElement("div");e.id="tst41";e.style.cssText="position:fixed;left:12px;right:12px;bottom:90px;z-index:99999;border-radius:12px;padding:12px 14px;color:#fff;font:600 14px/1.3 system-ui,sans-serif;text-align:center";document.body.appendChild(e)}
    e.style.background=mal?"#b91c1c":"#15803d";e.textContent=t;e.style.display="block";
    clearTimeout(e._t);e._t=setTimeout(function(){e.style.display="none"},3500);
  }
  document.addEventListener("click",function(ev){
    var b=ev.target.closest&&ev.target.closest("[data-tt]");
    if(!b)return;
    ev.preventDefault();
    var d=db();
    if(!adm()||!d){toast("Solo el administrador puede guardar",1);return}
    var k=b.getAttribute("data-tt"),o={};
    if(b.getAttribute("data-a")==="borrar"){o[k]=firebase.firestore.FieldValue.delete()}
    else{
      var inp=b.parentNode.querySelector("input"),p=parseInt(inp&&inp.value,10);
      if(isNaN(p)||p<0||p>100){toast("Pon un porcentaje entre 0 y 100",1);return}
      o[k]={p:p,t:Date.now()};
    }
    b.disabled=true;
    d.collection("config").doc("errores").set({tit:o},{merge:true}).then(function(){
      if(o[k]&&o[k].p!=null)TT[k]=o[k];else delete TT[k];
      toast("Guardado");draw();
    }).catch(function(){b.disabled=false;toast("No se ha podido guardar",1)});
  },true);
  window.TIT41=function(b){
    var p=b.parentNode.parentNode.querySelector(".infp.t41");
    if(p){p.parentNode.removeChild(p);b.className="inf";return}
    p=document.createElement("div");p.className="infp t41";
    p.innerHTML=INFO.split("\n").map(function(x){return "<p>"+e2(x)+"</p>"}).join("");
    b.parentNode.parentNode.insertBefore(p,b.parentNode.nextSibling);b.className="inf on";
  };
  var k0=window.k2cuotas;
  if(typeof k0!=="function")return;
  k2cuotas=function(c){
    var h=k0(c);
    try{
      if(!(c&&c.tipo==="jugador"&&c.q))return h;
      var no=c.q.filter(function(o){return o.b&&!anula(o.b)}).map(function(o){return o.b});
      if(!no.length)return h;
      var m=/^(.*?)\s+\d+(?:[.,]\d+)?\+/.exec(c.suceso||""),nom=m?m[1]:(c.suceso||"");
      var cuando=c.hora||((c.dia||"")+" "+(c.hm||""));
      var q="Según la prensa local y deportiva, ¿qué porcentaje de probabilidad hay de que "+nom+" ("+c.equipo+") sea titular en el partido "+c.local+" - "+c.visitante+" ("+[c.liga,cuando.trim()].filter(Boolean).join(", ")+")? "+
        "Busca alineaciones probables, lesiones, sanciones, rotaciones y declaraciones del entrenador en medios locales y deportivos. "+
        "Responde primero con un porcentaje y después con 2 o 3 líneas explicando por qué y qué fuentes has usado. Si no hay información, dilo.";
      var mejor=c.best&&c.best.b&&!anula(c.best.b)?c.best.b:null;
      var ley=mejor?e2(mejor)+" no anula si no es titular.":"No anulan si no es titular: "+no.map(e2).join(", ")+".";
      var btn='<span style="display:inline-flex;align-items:center;gap:6px"><a href="https://claude.ai/new?q='+encodeURIComponent(q)+'" target="_blank" rel="noopener" '+
        'style="background:var(--acbg);color:var(--ac);border:1.5px solid var(--ac);border-radius:999px;padding:6px 16px;font-weight:800;font-size:14px;text-decoration:none">¿Titular?</a>'+
        '<button type="button" class="inf" aria-label="Qué es esto: ¿Titular?" onclick="TIT41(this)">i</button></span>';
      var leg='<div class="k2f" style="margin:4px 0 0;text-align:right">'+ley+'</div>';
      var ck=clave(c),g=TT[ck];
      if(g&&g.p!=null)leg+='<div style="margin:6px 0 0;text-align:right;font-size:13px"><b style="color:var(--ac)">Titular según prensa: '+g.p+' %</b> <span style="color:var(--mu)">· consultado '+fh(g.t)+'</span>'+
        (adm()?' <button type="button" data-tt="'+e2(ck)+'" data-a="borrar" style="border:0;background:none;color:#b91c1c;font-size:12px;text-decoration:underline">borrar</button>':'')+'</div>';
      if(adm())leg+='<div style="margin:6px 0 0;text-align:right;font-size:13px"><span style="color:var(--mu)">Administrador:</span> <input type="number" inputmode="numeric" min="0" max="100" placeholder="%" style="width:64px;padding:5px;border:1px solid var(--line);border-radius:8px;font:inherit;background:var(--card);color:inherit"> <button type="button" data-tt="'+e2(ck)+'" style="border:1.5px solid var(--ac);background:var(--acbg);color:var(--ac);border-radius:8px;padding:5px 10px;font-weight:700">Guardar %</button></div>';
      var i=h.indexOf('<details class="mo"><summary>Más cuotas');
      if(i>=0){
        var j=h.indexOf("</details>",i);
        if(j>=0){
          j+=10;
          return h.slice(0,i)+'<div style="position:relative"><div style="position:absolute;right:0;top:0">'+btn+'</div>'+h.slice(i,j)+'</div>'+leg+h.slice(j);
        }
      }
      var k=h.indexOf('<div class="k2f">');
      var blk='<div style="text-align:right;margin-top:8px">'+btn+'</div>'+leg;
      return k>=0?h.slice(0,k)+blk+h.slice(k):h+blk;
    }catch(e){}
    return h;
  };
})();
