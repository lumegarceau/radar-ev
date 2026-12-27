// Betano EN PRUEBAS (solo administrador): vista propia en el Radar con las cuotas de Betano de la lista diaria.
// Datos: betano.json (se genera fuera del radar, una vez al día, con cuotas leídas en StatsHub).
// No se mezcla con las cuotas del radar, la estadística ni la calibración.
(function(){
  var B={d:null,carg:false,t:0,on:false};
  function adm(){return !!(window.CUENTA&&window.CUENTA.admin)}
  function carga(){
    if(B.carg||(B.d&&Date.now()-B.t<300000))return;B.carg=true;
    fetch("betano.json?t="+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()}).catch(function(){return {items:[],seguimiento:[],vacio:true}})
      .then(function(j){B.d=j;B.t=Date.now();B.carg=false;if(adm()&&S.tab==="radar"&&B.on)draw()});
  }
  function hora(s){return s?String(s).slice(8,10)+"/"+String(s).slice(5,7)+" "+String(s).slice(11,16):""}
  function pct(v){return (v>=0?"+":"")+(v*100).toLocaleString("es-ES",{minimumFractionDigits:1,maximumFractionDigits:1})+" %"}
  function fila(x){
    var E=window.RAX.E,f=window.RAX.f2;
    return '<div class="k2 n27" style="margin-bottom:10px"><div class="n-h"><div class="n-t"><b>'+E(x.local)+'</b><i>v</i><b>'+E(x.visitante)+'</b></div><span class="n-hr">'+E(hora(x.inicio))+'</span></div>'+
      '<div class="n-s">'+E(x.liga)+'</div>'+
      '<div class="n-big"><div class="n-a"><b>'+E(x.suceso)+'</b><span>L10 '+E(x.l10||"—")+' · L20 '+E(x.l20||"—")+'</span></div>'+
      '<div class="n-e"><u>EV ajust.</u><i class="'+(x.ev>=0?"pos":"neg")+'">'+pct(x.ev)+'</i><span>con la cuota de Betano</span></div></div>'+
      '<div class="k2t" style="grid-template-columns:1fr 1fr;margin-top:8px"><div><span>Betano</span><b>'+f(x.betano)+'</b></div><div><span>Mejor de las otras</span><b>'+f(x.otra)+' · '+E(x.otra_casa)+'</b></div></div></div>';
  }
  function balance(L){
    if(!L.length)return "";
    var E=window.RAX.E,f=window.RAX.f2,N={ganada:"✅",perdida:"❌",nula:"Nula",pendiente:"Pendiente"},g=0,n=0,b=0;
    L.forEach(function(r){if(r.estado==="ganada"){g++;n++;b+=r.betano-1}else if(r.estado==="perdida"){n++;b-=1}});
    return '<details class="n-d"><summary><span>Seguimiento: '+n+' resueltos de '+L.length+'</span><em>Ver detalle</em></summary>'+
      (n?'<p class="ra-nt">Ganados '+g+' de '+n+' · beneficio '+(b>=0?"+":"")+f(b)+' unidades apostando 1 a cada uno.'+(n<100?' Con menos de 100 no se puede concluir nada.':'')+'</p>':'')+
      '<table class="rs-t"><tr><th>Suceso</th><th>Betano</th><th>EV</th><th>Resultado</th></tr>'+
      L.slice(0,60).map(function(r){return '<tr><td>'+E(r.suceso)+'<br><small>'+E(r.partido)+' · '+E(hora(r.inicio))+'</small></td><td>'+f(r.betano)+'</td><td>'+pct(r.ev)+'</td><td>'+(N[r.estado]||E(r.estado))+'</td></tr>'}).join("")+'</table></details>';
  }
  function vista(){
    var h='<h2>Betano (en pruebas)</h2>';
    carga();
    if(!B.d)return h+'<div class="empty">Cargando…</div>';
    var L=(B.d.items||[]).filter(function(x){return Date.parse(x.inicio)>Date.now()}).sort(function(a,b){return b.ev-a.ev});
    var si=L.filter(function(x){return x.ok}),no=L.filter(function(x){return !x.ok});
    h+='<p class="ra-nt">Solo lo ves tú. No cuenta en la estadística ni en la calibración.'+(B.d.ts?' Cuotas leídas el '+window.RAX.E(hora(B.d.ts))+': pueden haber cambiado, compruébalas en Betano.':'')+'</p>'+balance(B.d.seguimiento||[]);
    if(!L.length)return h+'<div class="empty">'+(B.d.vacio?'Todavía no hay datos de Betano.':'No quedan partidos por empezar en la última lista.')+'</div>';
    h+='<div class="ra-l">Con valor: '+si.length+'</div>';
    h+=si.length?si.map(fila).join(""):'<div class="empty">Ninguno: en esta lista Betano no mejora a las otras casas con EV positivo.</div>';
    if(no.length)h+='<details class="n-d"><summary><span>Mirados sin valor: '+no.length+'</span><em>Ver detalle</em></summary>'+no.map(fila).join("")+'</details>';
    return h;
  }
  window.btOn=function(){B.on=true;p0("0")};
  // al pulsar «Radar» o «1ª parte» se sale de Betano
  var p0=window.p1On||function(){draw()};
  window.p1On=function(v){B.on=false;p0(v)};
  var d0=draw;
  draw=function(){
    var r=d0.apply(this,arguments);
    try{
      if(S.tab==="radar"&&adm()&&window.RAX){
        var a=document.getElementById("app"),f=a&&a.querySelector(".ra-f");
        if(f&&f.innerHTML.indexOf("p1On")>=0){
          if(B.on){
            var bs=f.querySelectorAll("button");for(var i=0;i<bs.length;i++)bs[i].className="";
          }
          f.insertAdjacentHTML("beforeend",'<button type="button" class="'+(B.on?"on":"")+'" onclick="btOn()">Betano</button>');
          if(B.on)a.innerHTML=f.outerHTML+vista();
        }
      }
    }catch(e){}
    return r;
  };
  try{if(S.data&&S.data.length)draw()}catch(e){}
})();
