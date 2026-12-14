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
  var REG={};   // datos de cada suceso para el panel, por clave de tarjeta
  function colN(p){return p>=70?"#15803d":p>=40?"#b45309":"#b91c1c"}
  function cuando(t){
    var d=new Date(t),n=new Date(),p=function(x){return (x<10?"0":"")+x},hm=p(d.getHours())+":"+p(d.getMinutes());
    return d.toDateString()===n.toDateString()?"hoy "+hm:p(d.getDate())+"/"+p(d.getMonth()+1)+" "+hm;
  }
  function panel(r){
    var g=TT[r.ck],tiene=g&&g.p!=null;
    var h='<div style="font-weight:800;font-size:15px">'+(tiene?'<span style="color:'+colN(g.p)+'">'+g.p+' % titular</span> <span style="font-weight:500;font-size:12px;color:var(--mu)">según prensa local · consultado '+cuando(g.t)+'</span>':'Titular según prensa local: <span style="color:var(--mu);font-weight:600">sin información todavía</span>')+'</div>';
    h+='<div style="margin:6px 0">'+e2(r.ley)+'.</div>';
    h+='<a href="'+r.url+'" target="_blank" rel="noopener" style="display:inline-block;border:1.5px solid var(--ac);color:var(--ac);background:var(--acbg);border-radius:999px;padding:6px 14px;font-weight:800;font-size:13px;text-decoration:none">Consultar con Claude</a>';
    h+='<div style="font-size:11px;color:var(--mu);margin-top:6px">Se abre Claude con la pregunta ya escrita (vale la cuenta gratuita). Dato orientativo; si no se envía sola, pulsa enviar.</div>';
    if(adm())h+='<div style="margin-top:8px"><input type="number" inputmode="numeric" min="0" max="100" placeholder="% titular" style="width:84px;padding:5px;border:1px solid var(--line);border-radius:8px;font:inherit;background:var(--card);color:inherit"> <button type="button" data-tt="'+e2(r.ck)+'" style="border:1.5px solid var(--ac);background:var(--acbg);color:var(--ac);border-radius:8px;padding:5px 10px;font-weight:700">Guardar</button>'+
      (tiene?' <button type="button" data-tt="'+e2(r.ck)+'" data-a="borrar" style="border:0;background:none;color:#b91c1c;font-size:12px;text-decoration:underline">borrar</button>':'')+'</div>';
    return h;
  }
  window.TIT41=function(b){
    var r=REG[b.getAttribute("data-r")];if(!r)return;
    var row=b.closest(".n-p")||b.closest(".k2p");if(!row)return;
    var p=row.parentNode.querySelector(".t41p");
    if(p){p.parentNode.removeChild(p);return}
    p=document.createElement("div");p.className="t41p";
    p.style.cssText="margin:8px 0 0;padding:10px 12px;border:1px solid var(--line);border-radius:12px;background:var(--card);font-size:13px";
    p.innerHTML=panel(r);
    row.parentNode.insertBefore(p,row.nextSibling);
  };
  var kh0=window.k2html;
  if(typeof kh0!=="function")return;
  k2html=function(c){
    var h=kh0(c);
    try{
      if(!(c&&c.tipo==="jugador"&&c.q))return h;
      var no=c.q.filter(function(o){return o.b&&!anula(o.b)}).map(function(o){return o.b});
      if(!no.length)return h;
      var m=/^(.*?)\s+\d+(?:[.,]\d+)?\+/.exec(c.suceso||""),nom=m?m[1]:(c.suceso||"");
      var cu=c.hora||((c.dia||"")+" "+(c.hm||""));
      var q="Según la prensa local y deportiva, ¿qué porcentaje de probabilidad hay de que "+nom+" ("+c.equipo+") sea titular en el partido "+c.local+" - "+c.visitante+" ("+[c.liga,cu.trim()].filter(Boolean).join(", ")+")? "+
        "Busca alineaciones probables, lesiones, sanciones, rotaciones y declaraciones del entrenador en medios locales y deportivos. "+
        "Responde primero con un porcentaje y después con 2 o 3 líneas explicando por qué y qué fuentes has usado. Si no hay información, dilo.";
      var ley=c.best&&c.best.b&&!anula(c.best.b)?c.best.b+" no anula si no es titular":"No anulan si no es titular: "+no.join(", ");
      var id=String(c.k||c.fixture+"|"+c.suceso),ck=clave(c),g=TT[ck],tiene=g&&g.p!=null;
      REG[id]={ck:ck,ley:ley,url:"https://claude.ai/new?q="+encodeURIComponent(q)};
      var bd='<button type="button" data-r="'+e2(id)+'" onclick="TIT41(this)" aria-label="Probabilidad de titular" title="Titular según prensa local" style="margin-left:8px;vertical-align:2px;min-width:28px;height:24px;padding:0 6px;border-radius:7px;font:800 12px/22px system-ui,sans-serif;'+
        (tiene?'border:0;background:'+colN(g.p)+';color:#fff':'border:1.5px solid var(--mu);background:transparent;color:var(--mu)')+'">'+(tiene?g.p:"T")+'</button>';
      var a=h.indexOf('class="n-p"'),z=-1;
      if(a>=0)z=h.indexOf("</b>",a);
      else{a=h.indexOf('<div class="k2n"><h3>');if(a>=0)z=h.indexOf("</h3>",a)}
      if(z<0)return h;
      return h.slice(0,z)+bd+h.slice(z);
    }catch(e){}
    return h;
  };
})();
