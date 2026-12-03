from pathlib import Path
base = Path(r"C:\Users\ESTHER M\Documents\jifunze_ai")
bp = base / "templates/base.html"
b = bp.read_text(encoding="utf-8")
# Add mobile hamburger menu (minimal insert)
if 'id="mobileMenu"' not in b:
    b = b.replace(
        '</head>',
        '''<style>
@media(max-width:900px){
  .jf-nav{display:none!important;}
  .mobile-toggle{display:inline-flex!important;}
  #mobileMenu{display:block;}
}
@media(min-width:901px){
  .mobile-toggle{display:none!important;}
  #mobileMenu{display:none!important;}
}
.mobile-toggle{border:none;background:none;color:#fff;cursor:pointer;padding:.4rem;border-radius:.5rem;align-items:center;justify-content:center;}
.mobile-toggle:hover{background:rgba(255,255,255,.1);}
.mobile-toggle svg{width:22px;height:22px;}
#mobileMenu{position:fixed;top:0;left:0;bottom:0;width:min(300px,80vw);background:#1B1F4B;transform:translateX(-105%);transition:transform .28s ease;z-index:200;padding:1rem;overflow-y:auto;}
#mobileMenu.open{transform:none;}
#mobileMenu a{display:block;color:#fff;padding:.6rem .8rem;border-radius:.5rem;text-decoration:none;font-weight:600;font-size:.85rem;margin-bottom:.3rem;}
#mobileMenu a:hover{background:rgba(201,162,39,.2);}
#mobileScrim{position:fixed;inset:0;background:rgba(15,23,42,.5);z-index:150;opacity:0;pointer-events:none;transition:opacity .2s;}
#mobileScrim.open{opacity:1;pointer-events:auto;}
</style>
</head>''',
        1
    )
    b = b.replace(
        '<header class="jf-header">',
        '<div id="mobileScrim"></div><div id="mobileMenu"><a href="/">Dashboard</a><a href="/learn/">Learning Companion</a><a href="/studio/">Teacher Studio</a><a href="/marking/">Script Marking</a><a href="/generator/">Generator</a><a href="/parent/">Parent Portal</a><a href="/analytics/">Analytics</a><a href="/bulk-import/">Bulk Import</a><a href="/accounts/logout/">Sign out</a></div><header class="jf-header">',
        1
    )
    b = b.replace(
        '<nav class="jf-nav">',
        '<button class="mobile-toggle" onclick="document.getElementById(\'mobileMenu\').classList.add(\'open\');document.getElementById(\'mobileScrim\').classList.add(\'open\');"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12h18M3 6h18M3 18h18"/></svg></button>\n    <nav class="jf-nav">',
        1
    )
    b = b.replace(
        '</body>',
        '''<script>document.getElementById("mobileScrim").onclick=function(){document.getElementById("mobileMenu").classList.remove("open");this.classList.remove("open");};</script>
</body>''',
        1
    )
    bp.write_text(b, encoding="utf-8", newline="\n")
print("4/5: mobile-responsive sidebar added to base.html")
