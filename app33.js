// Aviso legal a pantalla completa cada vez que se abre la app (A/B/C alternando)
(function(){
  var AV=window.AVISOS_LEGALES||["La ludopatía es un riesgo del juego"];
  var n=0;
  try{n=parseInt(localStorage.getItem("ev_aviso")||"0",10)||0;localStorage.setItem("ev_aviso",String((n+1)%3))}catch(e){n=Math.floor(Math.random()*3)}
  var st=document.createElement("style");
  st.textContent="#avl{position:fixed;left:0;top:0;right:0;bottom:0;z-index:99999;background:rgba(0,0,0,.55);display:flex;flex-direction:column;align-items:center;justify-content:center;padding:16px;box-sizing:border-box}"+
    "#avl .w{width:min(88vw,430px)}"+
    "#avl button{display:block;margin:0 0 10px auto;background:#fff;color:#000;border:3px solid #1b7a52;border-radius:12px;font:500 20px Arial,Helvetica,sans-serif;padding:10px 30px}"+
    "#avl .c{background:#fff;color:#000;border:14px solid #000;outline:2px solid #fff;padding:30px 22px;text-align:center;font-family:Arial,Helvetica,sans-serif}"+
    "#avl .t{font-size:27px;line-height:1.25;font-weight:400;margin:0 0 22px}"+
    "#avl .p{font-size:16px;line-height:1.7}";
  document.head.appendChild(st);
  function abre(){
    if(document.getElementById("avl"))return;
    var d=document.createElement("div");d.id="avl";d.setAttribute("role","dialog");
    d.innerHTML='<div class="w"><button type="button" id="avc">Cerrar</button><div class="c"><div class="t">'+AV[n%AV.length]+'</div><div class="p">Solo para mayores de 18 años<br>www.juegoseguro.es</div></div></div>';
    document.body.appendChild(d);
    document.getElementById("avc").onclick=function(){d.parentNode&&d.parentNode.removeChild(d)};
  }
  if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",abre);else abre();
})();
// fin
