import sys, os, json
from playwright.sync_api import sync_playwright
# python3 modelos/render.py '[["/abs/arte.html",1080,1350,"/abs/arte.jpg"], ...]'
CH = "/usr/bin/google-chrome"
with sync_playwright() as p:
    b = p.chromium.launch(**({"executable_path": CH} if os.path.exists(CH) else {}), args=["--no-sandbox"])
    for html, w, h, out in json.loads(sys.argv[1]):
        g = b.new_page(viewport={"width": w, "height": h}); g.goto("file://" + html); g.evaluate("document.fonts.ready"); g.wait_for_timeout(300)
        for x in g.evaluate("""()=>{const W=innerWidth,H=innerHeight,r=[];for(const e of document.querySelectorAll('body *')){if(e.tagName=='STYLE'||![...e.childNodes].some(n=>n.nodeType==3&&n.data.trim()))continue;const b=e.getBoundingClientRect();if(b.left<40||b.right>W-20||b.top<20||b.bottom>H-20)r.push('fora da área: '+e.textContent.trim().slice(0,40))}return r}"""): print("AVISO", out, x)
        g.screenshot(path=out, type="jpeg", quality=93); g.close()
    b.close()
