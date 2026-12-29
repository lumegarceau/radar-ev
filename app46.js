// Rachas › Informe para el canal (solo administrador): elegir, filtrar y ordenar rachas o H2H y sacar una imagen con escudos y caras.
(function(){
  var INF={open:false,src:"rachas",liga:{},dia:"todos",tipo:"todos",niv:{dificil:1,medio:1,facil:1},qmin:"",qmax:"",emin:"",pmin:"",max:"12",porj:"",ord:"racha",modo:"cons",solo:1,nuevo:1,ev:1,tit:"",ex:{},img:null,msg:"",h2h:null,carg:false};
  var IMGB="https://media.api-sports.io/football/";
  function adm(){return !!(window.CUENTA&&CUENTA.admin)}
  function E(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
  function num(v){v=String(v==null?"":v).replace(",",".").trim();if(v==="")return null;var n=parseFloat(v);return isNaN(n)?null:n}
  function f2(x){return Number(x).toFixed(2).replace(".",",")}
  var MKJ={sot:"remates a puerta",shots:"remates",drawn:"faltas recibidas",tk:"entradas",goals:"goles",fouls:"faltas",saves:"paradas"};
  var MKE={goals1:"goles en la 1ª parte",corners:"córners",cards:"tarjetas",shots:"remates",sot:"remates a puerta",fouls:"faltas"};
  function mkt(x){
    if(x.tipo==="jugador"){
      if(x.mercado==="goals")return x.n>1?x.n+"+ goles":"Marca gol";
      return x.n+"+ "+(MKJ[x.mercado]||x.mercado);
    }
    return x.n+"+ "+(MKE[x.mercado]||x.mercado);
  }
  function dayStr(ts){var d=new Date(ts*1000),p=function(n){return (n<10?"0":"")+n};return d.getFullYear()+"-"+p(d.getMonth()+1)+"-"+p(d.getDate())}
  function viva(h){var n=0;for(var i=h.length-1;i>=0&&h[i];i--)n++;return n}
  // H2H: misma normalización que la pestaña H2H
  function normH(x){
    var p=(x.aciertos+1)/(x.total+2),ser=x.serie||[],o=Object.assign({},x);
    o.prob=p;o.justa=1/p;o.ev=x.mejor?p*x.mejor-1:null;
    o.hist=ser.map(function(s){return x.mas?s.g:(s.v>=x.n?1:0)});
    o.viva=viva(o.hist);o.dia=dayStr(x.ts);o.h2hx=x.aciertos+"/"+x.total;
    return window.evIgual?evIgual(o):o;
  }
  function cargaH(){
    if(INF.h2h||INF.carg)return;INF.carg=true;
    fetch("h2h.json?t="+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()}).catch(function(){return {items:[]}})
      .then(function(j){INF.h2h=(j.items||[]).filter(function(x){return !x.mas}).map(normH);INF.carg=false;if(S.tab==="rachas")draw()});
  }
  function fuente(){
    if(INF.src==="h2h"){cargaH();return INF.h2h}
    if(!RA.data)return null;
    return (RA.data.items||[]).map(function(x){var o=x;if(o.viva==null)o.viva=viva(o.hist||[]);return o});
  }
  function ac(x){var l=(x.hist||[]).slice(-20),a=l.reduce(function(s,v){return s+(v?1:0)},0);return {a:a,n:l.length,r:l.length?a/l.length:0}}
  function clave(x){return [x.fixture,x.pid||x.tid,x.mercado,x.n,x.alcance||""].join("|")}
  function ordFn(o){
    return function(a,b){
      if(o==="ev"){var ea=a.ev==null?-9:a.ev,eb=b.ev==null?-9:b.ev;if(ea!==eb)return eb-ea}
      else if(o==="cuota"){if((b.mejor||0)!==(a.mejor||0))return (b.mejor||0)-(a.mejor||0)}
      else if(o==="hora"){if(a.ts!==b.ts)return a.ts-b.ts}
      else if(o==="racha"&&INF.modo==="mayor"){var A=ac(a),B=ac(b);if(B.r!==A.r)return B.r-A.r;if(B.n!==A.n)return B.n-A.n;if(b.viva!==a.viva)return b.viva-a.viva}
      else if(o==="racha"){if(b.viva!==a.viva)return b.viva-a.viva;var ra=(a.total?a.aciertos/a.total:0),rb=(b.total?b.aciertos/b.total:0);if(INF.src==="h2h"&&ra!==rb)return rb-ra}
      return b.prob-a.prob||a.ts-b.ts;
    };
  }
  function filtrada(L){
    var ahora=Date.now()/1000,q1=num(INF.qmin),q2=num(INF.qmax),e1=num(INF.emin),p1=num(INF.pmin),mx=parseInt(INF.max,10)||12,pj=parseInt(INF.porj,10)||0;
    var ligas=Object.keys(INF.liga).filter(function(k){return INF.liga[k]});
    var F=L.filter(function(x){
      if(INF.nuevo&&!(x.ts>ahora))return false;
      if(ligas.length&&ligas.indexOf(x.liga)<0)return false;
      if(INF.dia!=="todos"&&x.dia!==INF.dia)return false;
      if(INF.tipo!=="todos"&&x.tipo!==INF.tipo)return false;
      if(INF.src==="rachas"&&!INF.niv[x.nivel])return false;
      if(INF.solo&&!x.mejor)return false;
      if(q1!=null&&!(x.mejor>=q1))return false;
      if(q2!=null&&!(x.mejor<=q2))return false;
      if(e1!=null&&!(x.ev!=null&&x.ev*100>=e1))return false;
      if(p1!=null&&!(x.prob*100>=p1))return false;
      return true;
    }).sort(ordFn(INF.ord));
    var cnt={};
    if(pj)F=F.filter(function(x){var k=x.nombre||x.equipo,c=(cnt[k]=(cnt[k]||0)+1);return c<=pj});
    return {todas:F,top:F.slice(0,mx)};
  }
  function chip(txt,on,fn){return '<button type="button" class="'+(on?"on":"")+'" onclick="'+fn+'">'+E(txt)+'</button>'}
  function numIn(k,tit,ph){return '<label>'+tit+'<input type="text" inputmode="decimal" placeholder="'+(ph||"—")+'" value="'+E(INF[k])+'" onchange="infSet(\''+k+'\',this.value)"></label>'}
  window.infSet=function(k,v){INF[k]=v;INF.img=null;draw()};
  window.infLiga=function(l){if(l==="")INF.liga={};else INF.liga[l]=INF.liga[l]?0:1;INF.img=null;draw()};
  window.infNiv=function(k){INF.niv[k]=INF.niv[k]?0:1;INF.img=null;draw()};
  window.infTog=function(k){INF[k]=INF[k]?0:1;INF.img=null;draw()};
  window.infEx=function(k){INF.ex[k]=INF.ex[k]?0:1;INF.img=null;draw()};
  window.infAbrir=function(src){INF.open=true;if(src)INF.src=src;INF.img=null;INF.msg="";draw();window.scrollTo(0,0)};
  window.infCerrar=function(){INF.open=false;INF.img=null;draw()};
  function titulo(F){
    if(INF.tit)return INF.tit;
    var ls=Object.keys(INF.liga).filter(function(k){return INF.liga[k]});
    var base=INF.src==="h2h"?"H2H":"Rachas";
    if(ls.length===1)return base+" "+ls[0];
    if(ls.length>1&&ls.length<=3)return base+" · "+ls.join(" · ");
    return base+" de hoy";
  }
  function subt(F){
    var p=[];
    if(INF.dia!=="todos")p.push(window.RAX.diaL(INF.dia));
    else{var d=dayStr(Date.now()/1000);p.push("Hoy")}
    p.push(F.length+(F.length===1?" suceso":" sucesos"));
    var q=num(INF.qmin);if(q!=null)p.push("cuota > "+f2(q).replace(/,00$/,""));
    return p.join(" · ");
  }
  function panel(){
    var h='<h2>Informe para el canal</h2><div class="ra-f"><button type="button" onclick="infCerrar()">← Volver</button></div>';
    var L=fuente();
    h+='<div class="ra-l">Origen</div><div class="ra-f">'+chip("Rachas",INF.src==="rachas","infSet('src','rachas')")+chip("H2H",INF.src==="h2h","infSet('src','h2h')")+'</div>';
    if(!L)return h+'<div class="empty">Cargando…</div>';
    var ligas=[],dias=[];
    L.forEach(function(x){if(ligas.indexOf(x.liga)<0)ligas.push(x.liga);if(dias.indexOf(x.dia)<0)dias.push(x.dia)});
    ligas.sort(function(a,b){var i=LIGAS.indexOf(a),j=LIGAS.indexOf(b);return (i<0?99:i)-(j<0?99:j)||a.localeCompare(b)});
    dias.sort();
    h+='<div class="ra-l">Ligas (puedes marcar varias)</div><div class="ra-f">'+chip("Todas",!Object.keys(INF.liga).some(function(k){return INF.liga[k]}),"infLiga('')")+ligas.map(function(l){return chip(l,INF.liga[l],"infLiga('"+l.replace(/'/g,"\\'")+"')")}).join("")+'</div>';
    h+='<div class="ra-l">Día</div><div class="ra-f">'+chip("Todos",INF.dia==="todos","infSet('dia','todos')")+dias.map(function(d){return chip(window.RAX.diaL(d),INF.dia===d,"infSet('dia','"+d+"')")}).join("")+'</div>';
    h+='<div class="ra-l">Quién</div><div class="ra-f">'+chip("Todos",INF.tipo==="todos","infSet('tipo','todos')")+chip("Jugadores",INF.tipo==="jugador","infSet('tipo','jugador')")+chip("Equipos",INF.tipo==="equipo","infSet('tipo','equipo')")+'</div>';
    if(INF.src==="rachas")h+='<div class="ra-l">Dificultad</div><div class="ra-f">'+chip("Difíciles",INF.niv.dificil,"infNiv('dificil')")+chip("Medios",INF.niv.medio,"infNiv('medio')")+chip("Fáciles",INF.niv.facil,"infNiv('facil')")+'</div>';
    h+='<div class="rs-i">'+numIn("qmin","Cuota mín.")+numIn("qmax","Cuota máx.")+numIn("emin","EV mín. (%)")+numIn("pmin","Prob. mín. (%)")+'</div>';
    h+='<div class="ra-l">Tipo de racha</div><div class="ra-f">'+[["cons","Consecutivas (seguidos)"],["mayor","Mayores (aciertos en últ. 20)"]].map(function(o){return chip(o[1],INF.modo===o[0],"infSet('modo','"+o[0]+"')")}).join("")+'</div>';
    h+='<div class="ra-l">Ordenar por</div><div class="ra-f">'+[["racha","Racha"],["prob","Probabilidad"],["ev","EV"],["cuota","Cuota"],["hora","Hora"]].map(function(o){return chip(o[1],INF.ord===o[0],"infSet('ord','"+o[0]+"')")}).join("")+'</div>';
    h+='<div class="ra-f">'+chip("Solo con cuota",INF.solo,"infTog('solo')")+chip("Solo partidos sin empezar",INF.nuevo,"infTog('nuevo')")+chip("Mostrar cuota estimada y EV",INF.ev,"infTog('ev')")+'</div>';
    h+='<div class="rs-i">'+numIn("max","Cuántos en la imagen","12")+numIn("porj","Máx. por jugador/equipo","sin límite")+'<label>Título<input type="text" placeholder="automático" value="'+E(INF.tit)+'" onchange="infSet(\'tit\',this.value)"></label></div>';
    var R=filtrada(L),top=R.top.filter(function(x){return !INF.ex[clave(x)]});
    h+='<div class="ra-l">'+R.todas.length+' cumplen · se dibujan '+Math.min(top.length,R.top.length)+' (quita las que no quieras)</div>';
    h+=R.top.map(function(x){
      var k=clave(x).replace(/'/g,""),on=!INF.ex[clave(x)];
      var ev=x.ev==null?"":' · EV '+(x.ev>=0?"+":"")+Math.round(x.ev*100)+'%';
      return '<label class="rs-r" style="cursor:pointer"><div><b>'+E(x.nombre||x.equipo)+'</b> · '+E(mkt(x))+'<small>'+E(x.local)+' – '+E(x.visitante)+' · '+E(String(x.hora).slice(-5))+' · '+(INF.src==="h2h"?'H2H '+x.h2hx+' · ':'')+(INF.modo==='mayor'?ac(x).a+'/'+ac(x).n+' últ.20 · ':'')+x.viva+' seguidos · '+Math.round(x.prob*100)+'% · '+(x.mejor?f2(x.mejor)+' '+E(x.casa||""):'sin cuota')+ev+'</small></div><input type="checkbox" '+(on?"checked":"")+' onchange="infEx(\''+clave(x).replace(/'/g,"\\'")+'\')"></label>';
    }).join("");
    if(!R.top.length)h+='<div class="empty">Ninguno con estos filtros.</div>';
    else h+='<div class="ra-f" style="margin-top:12px"><button type="button" class="on" style="padding:12px 18px" onclick="infGenerar()">Generar imagen</button></div>';
    if(INF.msg)h+='<p class="ra-nt">'+E(INF.msg)+'</p>';
    if(INF.img)h+='<div class="ra-f"><button type="button" class="on" onclick="infBajar()">Descargar imagen</button><button type="button" onclick="infCompartir()">Compartir</button></div><img src="'+INF.img.url+'" alt="" style="width:100%;border:1px solid var(--line);border-radius:12px;margin-top:8px">';
    return h;
  }
  // ---------- imagen ----------
  var FF="system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif";
  function rr(x,a,b,w,h,r){x.beginPath();x.moveTo(a+r,b);x.arcTo(a+w,b,a+w,b+h,r);x.arcTo(a+w,b+h,a,b+h,r);x.arcTo(a,b+h,a,b,r);x.arcTo(a,b,a+w,b,r);x.closePath()}
  function tx(x,t,a,b,sz,col,w,al,mw){var s=sz;x.font=(w||"600")+" "+s+"px "+FF;if(mw){while(x.measureText(t).width>mw&&s>14){s-=2;x.font=(w||"600")+" "+s+"px "+FF}}x.fillStyle=col;x.textAlign=al||"left";x.textBaseline="alphabetic";x.fillText(t,a,b)}
  function pic(x,im,a,b,w,h){if(!im)return;var r=Math.min(w/im.width,h/im.height),iw=im.width*r,ih=im.height*r;x.drawImage(im,a+(w-iw)/2,b+(h-ih)/2,iw,ih)}
  function ini(n){var p=String(n).split(" ").filter(Boolean);return ((p[0]||"")[0]||"")+((p.length>1?p[p.length-1][0]:"")||"")}
  var CORTO={"Real Sociedad":"R. Sociedad","Rayo Vallecano":"Rayo","Athletic Club":"Athletic","Atletico Madrid":"Atlético","Racing Santander":"Racing"};
  function nm(n){return CORTO[n]||n}
  function genera(F){
    var urls=[];
    F.forEach(function(d){urls.push(d.tipo==="jugador"&&d.pid?IMGB+"players/"+d.pid+".png":null);urls.push(IMGB+"teams/"+d.tid+".png");urls.push(IMGB+"teams/"+d.hid+".png")});
    var ls=Object.keys(INF.liga).filter(function(k){return INF.liga[k]}),lid=null;
    if(ls.length===1)F.forEach(function(d){if(d.liga===ls[0])lid=d.lid});
    urls.push(lid?IMGB+"leagues/"+lid+".png":null);urls.push("canal.png");
    return Promise.all(urls.map(cimg)).then(function(im){
      var n=F.length,W=1080,top=250,RH=112,H=top+n*RH+190,ev=INF.ev;
      var cv=document.createElement("canvas");cv.width=W;cv.height=H;var x=cv.getContext("2d");
      x.fillStyle="#f4f6f8";x.fillRect(0,0,W,H);x.fillStyle="#0f9d58";x.fillRect(0,0,W,16);
      pic(x,im[im.length-1],40,44,120,120);
      tx(x,titulo(F),185,104,56,"#18222d","800","left",ls.length===1&&lid?640:840);
      tx(x,subt(F),185,150,27,"#667585","600","left",780);
      tx(x,INF.src==="h2h"?"Racha = veces seguidas contra este rival · H2H = aciertos contra él"+(ev?" · EV frente a nuestra cuota estimada":""):(INF.modo==="mayor"?"Mayores rachas = más aciertos en los últimos 20 partidos":"Racha = partidos seguidos cumpliéndolo")+(ev?" · EV frente a nuestra cuota estimada":""),185,190,23,"#0f9d58","700","left",860);
      pic(x,im[im.length-2],W-150,50,100,100);
      F.forEach(function(d,i){
        var y=top+i*RH,b=i*3,J=d.tipo==="jugador",cx=100,cy=y+(RH-12)/2;
        rr(x,40,y,1000,RH-12,22);x.fillStyle="#ffffff";x.fill();x.strokeStyle="#e2e7ec";x.lineWidth=2;x.stroke();
        if(J){
          x.save();x.beginPath();x.arc(cx,cy,40,0,Math.PI*2);x.closePath();x.fillStyle="#e7f6ee";x.fill();x.clip();
          if(im[b])x.drawImage(im[b],cx-40,cy-40,80,80);
          x.restore();
          if(!im[b])tx(x,ini(d.nombre),cx,cy+10,30,"#0f9d58","800","center");
          if(im[b+1]){x.beginPath();x.arc(cx+30,cy+30,17,0,Math.PI*2);x.fillStyle="#fff";x.fill();pic(x,im[b+1],cx+16,cy+16,28,28)}
        }else{
          x.beginPath();x.arc(cx,cy,40,0,Math.PI*2);x.fillStyle="#f4f6f8";x.fill();
          if(im[b+1])pic(x,im[b+1],cx-30,cy-30,60,60);else tx(x,ini(d.equipo),cx,cy+10,30,"#0f9d58","800","center");
        }
        var tw=ev?370:470,nom=J?d.nombre:d.equipo;
        tx(x,nom,165,y+34,33,"#18222d","800","left",tw);
        tx(x,mkt(d),165,y+64,28,"#0f9d58","800","left",tw);
        pic(x,im[b+2],165,y+72,20,20);
        tx(x,nm(d.local)+" – "+nm(d.visitante)+" · "+String(d.hora).slice(-5),191,y+89,20,"#667585","600","left",tw-25);
        var c1=ev?598:640,c2=ev?692:760,c3=790;
        var l20=(d.hist||[]).slice(-20),a20=l20.reduce(function(s,v){return s+(v?1:0)},0),MY=INF.modo==="mayor";
        if(MY){tx(x,a20+"/"+l20.length,c1,y+50,40,"#0f9d58","800","center");tx(x,"últ. "+l20.length,c1,y+80,18,"#667585","600","center")}
        else{tx(x,String(d.viva),c1,y+50,46,"#0f9d58","800","center");tx(x,"seguidos",c1,y+80,18,"#667585","600","center")}
        if(MY){tx(x,String(d.viva),c2,y+50,32,"#18222d","800","center");tx(x,"seguidos",c2,y+80,18,"#667585","600","center")}
        else if(INF.src==="h2h"){tx(x,d.h2hx,c2,y+50,32,"#18222d","800","center");tx(x,"H2H",c2,y+80,18,"#667585","600","center")}
        else{tx(x,a20+"/"+l20.length,c2,y+50,32,"#18222d","800","center");tx(x,"últ. "+l20.length,c2,y+80,18,"#667585","600","center")}
        if(ev){tx(x,f2(1/d.prob),c3,y+50,32,"#18222d","800","center");tx(x,"estimada",c3,y+80,18,"#667585","600","center")}
        if(d.mejor){
          var evp=d.ev==null?null:Math.round(d.ev*100),pos=evp==null||evp>=0,col=pos?"#0f9d58":"#d9534f";
          if(ev&&evp!=null){
            rr(x,858,y+8,166,84,16);x.fillStyle=pos?"#e7f6ee":"#fdeceb";x.fill();x.strokeStyle=col;x.lineWidth=2;x.stroke();
            tx(x,d.casa||"",941,y+28,17,"#667585","700","center",150);
            tx(x,f2(d.mejor),941,y+58,34,col,"800","center");
            tx(x,"EV "+(pos?"+":"")+evp+" %",941,y+82,22,col,"800","center");
          }else{
            rr(x,858,y+14,166,72,16);x.fillStyle="#e7f6ee";x.fill();x.strokeStyle="#0f9d58";x.lineWidth=2;x.stroke();
            tx(x,f2(d.mejor),941,y+56,38,"#0f9d58","800","center");
            tx(x,d.casa||"",941,y+78,19,"#667585","700","center",150);
          }
        }
      });
      var fy=top+n*RH+10;
      x.fillStyle="#e2e7ec";x.fillRect(40,fy,1000,2);
      tx(x,SITIO,60,fy+54,40,"#0f9d58","800","left",960);
      tx(x,"+18 · Juega con responsabilidad · Información estadística, no recomendación de apuesta.",60,fy+92,22,"#667585","500","left",960);
      tx(x,"Las cuotas pueden cambiar. Comprueba el valor final en la casa de apuestas.",60,fy+120,22,"#667585","500","left",960);
      return new Promise(function(ok){try{cv.toBlob(function(b){ok(b)},"image/png")}catch(e){ok(null)}});
    });
  }
  window.infGenerar=function(){
    var L=fuente();if(!L)return;
    var R=filtrada(L),F=R.top.filter(function(x){return !INF.ex[clave(x)]});
    if(!F.length){INF.msg="No hay nada que dibujar.";draw();return}
    INF.msg="Preparando la imagen…";draw();
    genera(F).then(function(b){
      if(!b){INF.msg="No se pudo crear la imagen.";draw();return}
      INF.img={blob:b,url:URL.createObjectURL(b)};INF.msg="";draw();
    });
  };
  function nombreArch(){return "informe-"+(INF.src==="h2h"?"h2h":"rachas")+"-"+dayStr(Date.now()/1000)+".png"}
  window.infBajar=function(){
    if(!INF.img)return;var a=document.createElement("a");a.href=INF.img.url;a.download=nombreArch();document.body.appendChild(a);a.click();a.remove();
  };
  window.infCompartir=function(){
    if(!INF.img)return;var f=new File([INF.img.blob],nombreArch(),{type:"image/png"});
    if(navigator.canShare&&navigator.canShare({files:[f]}))navigator.share({files:[f]}).catch(function(){});else infBajar();
  };
  // ---------- enganche en la pestaña Rachas ----------
  var r0=window.rachasHtml;
  window.rachasHtml=function(){
    if(!adm()){INF.open=false;return r0()}
    if(INF.open)return panel();
    var html=r0();
    var src=(typeof RA!=="undefined"&&RA.vista==="h2h")?"h2h":"rachas";
    var btn='<div class="ra-f"><button type="button" class="on" onclick="infAbrir(\''+src+'\')">Crear informe para el canal</button></div>';
    return html.indexOf("</h2>")>=0?html.replace("</h2>","</h2>"+btn):btn+html;
  };
})();
