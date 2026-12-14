// Mejoras: 4 dias de radar (hasta +3), Top 5 siempre visibles en la lista, pestañas superiores que caben, icono Surebets.
(function(){
  // 1) dias: ayer, hoy, +1, +2, +3
  window.diasTabs=function(){
    var h=hoyS(),ds=[addd(h,-1),h,addd(h,1),addd(h,2),addd(h,3)];
    var nm=["Ayer","Hoy","Mañana",null,null];
    return '<div class="dias">'+ds.map(function(d,i){
      var n=S.data.filter(function(c){return c.dia===d}).length;
      var cls="dia"+(i===1?" hoy":"")+(S.dia===d?" on":"");
      var t=nm[i]||cap(fl(d,{weekday:"short"})).replace(".","");
      return '<button class="'+cls+'" onclick="sD(\''+d+'\')"><span>'+t+'</span><b>'+fl(d,{day:"numeric",month:"short"})+'</b><i>'+n+' sel.</i></button>';
    }).join("")+"</div>";
  };
  // 2) los Top 5 (prob y EV) tambien salen en la lista aunque haya dos lineas
  var pr0=window.pickRep;
  if(typeof pr0==="function")window.pickRep=function(rows){
    var s=pr0(rows);
    try{
      top5g(rows,function(c){return c.prob}).forEach(function(c){s[kf(c)]=1});
      top5g(rows,function(c){return c.ev}).forEach(function(c){s[kf(c)]=1});
    }catch(e){}
    return s;
  };
  // 10) pestañas superiores: reparten el ancho y caben todas
  var st=document.createElement("style");
  st.textContent="nav{display:flex!important;overflow:hidden!important;gap:3px!important;padding:8px 4px!important}"+
   "nav button{flex:1 1 0!important;min-width:0!important;justify-content:center;padding:8px 2px!important;gap:3px!important;font-size:11.5px!important;overflow:hidden}"+
   "nav button svg{width:14px!important;height:14px!important;flex:none}"+
   ".dias{gap:4px!important}.dia{min-width:0}.dia.hoy{flex:1.4!important;padding:12px 2px!important}.dia span{font-size:11px!important}.dia b{font-size:13px!important}.dia.hoy b{font-size:15px!important}.dia i{font-size:10px!important}";
  document.head.appendChild(st);
  // 8) icono apreton de manos para Surebets
  var HAND='<svg viewBox="0 0 24 24"><path d="M2 11l4-4 4 1 3-2 5 3 4 1"/><path d="M2 11l5 6c.7.8 1.8.8 2.5.1l.5-.5"/><path d="M22 12l-5 5c-.7.7-1.8.7-2.5 0l-3-3"/><path d="M9 14l2 2c.6.6 1.6.6 2.2 0M7 12l3 3"/></svg>';
  var n0=window.nav;
  if(typeof n0==="function")window.nav=nav=function(){
    n0.apply(this,arguments);
    try{var b=document.querySelector('#nav button[data-t="surebets"]');
      if(b){var o=b.querySelector("svg");if(o)o.remove();b.insertAdjacentHTML("afterbegin",HAND);}}catch(e){}
  };
})();
