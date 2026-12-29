// Resultados: se puede ordenar cada tabla tocando el título de una columna (mayor a menor / menor a mayor).
(function(){
  var TS={};
  var st=document.createElement("style");
  st.textContent=".tbl th.srt{cursor:pointer;white-space:nowrap;user-select:none}.tbl th.srt i{font-style:normal;font-size:11px;opacity:.45;margin-left:3px}.tbl th.srt.on i{opacity:1;color:var(--ac,#1f8f4e)}";
  document.head.appendChild(st);
  function num(t){
    t=String(t).replace(/ /g," ").trim();
    var m=t.match(/[-+−–]?\s*\d+(?:[.,]\d+)?/);
    if(!m||/^[-–—]$/.test(t))return null;
    var s=m[0].replace(/\s/g,"").replace("−","-").replace("–","-").replace(",",".");
    var v=parseFloat(s);
    return isNaN(v)?null:v;
  }
  function sortable(tb){
    var rows=tb.rows;
    if(rows.length<4)return false;
    if(tb.querySelector(".t5c"))return false;
    var h0=(rows[0].cells[0]||{}).textContent||"";
    if(/^(Lista|Día)$/i.test(h0.trim()))return false;
    return true;
  }
  function aplica(tb,idx){
    var key=idx+"|"+Array.prototype.map.call(tb.rows[0].cells,function(c){return c.hasAttribute("data-t")?c.getAttribute("data-t"):c.textContent}).join("|");
    var s=TS[key];
    var ths=tb.rows[0].cells;
    Array.prototype.forEach.call(ths,function(th,i){
      if(!th.hasAttribute("data-t"))th.setAttribute("data-t",th.textContent);
      th.className="srt"+(s&&s.c===i?" on":"");
      th.innerHTML=esc(th.getAttribute("data-t"))+"<i>"+(s&&s.c===i?(s.d>0?"▲":"▼"):"↕")+"</i>";
      th.onclick=function(){
        var n=TS[key];
        if(n&&n.c===i)n={c:i,d:-n.d};
        else n={c:i,d:(i===0?1:-1)};
        TS[key]=n;aplica(tb,idx);
      };
    });
    if(!s)return;
    var body=Array.prototype.slice.call(tb.rows,1);
    var orig=body.map(function(r,i){return {r:r,i:i}});
    orig.forEach(function(o){
      o.t=o.r.cells[s.c]?o.r.cells[s.c].textContent:"";
      o.n=num(o.t);
      o.gris=/var\(--mu\)/.test((o.r.cells[0]||{}).innerHTML||"");
    });
    orig.sort(function(a,b){
      if(a.gris!==b.gris&&s.c!==0)return a.gris?1:-1;
      if(s.c===0)return s.d*a.t.localeCompare(b.t,"es",{numeric:true});
      if(a.n==null&&b.n==null)return a.i-b.i;
      if(a.n==null)return 1;
      if(b.n==null)return -1;
      return a.n===b.n?a.i-b.i:s.d*(a.n-b.n);
    });
    orig.forEach(function(o){tb.appendChild(o.r)});
  }
  function post(){
    if(S.tab!=="resultados"&&S.tab!=="errores")return;
    var tbs=document.querySelectorAll("table.tbl");
    Array.prototype.forEach.call(tbs,function(tb,i){if(sortable(tb))aplica(tb,i)});
  }
  var d0=draw;
  draw=function(){var r=d0.apply(this,arguments);try{post()}catch(e){}return r};
  post();
})();
// fin
