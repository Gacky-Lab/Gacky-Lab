"""Bundle the demo in the offline edition. The web edition fetches it on demand."""
import base64
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

app=Path(__file__).resolve().parent
version="0.11.0"
out=app.parents[1]/f"outputs/releases/FADERA-{version}"
out.mkdir(parents=True,exist_ok=True)
text=lambda name:(app/name).read_text(encoding="utf-8")
profile=json.dumps(json.loads(text("profiles.json")),separators=(",",":"))
html=text("index.html").replace("<!-- ENGINE AND PROFILES -->",'<script id="dsp">'+text("engine.js")+'</script>\n<script>const PROFILE='+profile+';</script>')
english=json.dumps(json.loads(text("en.json")),ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
listener=json.dumps(text("listener.html"),ensure_ascii=False).replace("<","\\u003c")
html=html.replace("<!-- APPLICATION -->",'<script id="phraseDSP">'+text("phrase-tools.js")+'</script>\n<script>const LISTENER_TEMPLATE='+listener+";\nconst EN="+english+";\n"+text("locale.js")+"\n"+text("app.js")+"\n"+text("workbench.js")+"</script>")
html=html.replace("<!-- WORKSPACE STYLES -->","<style>"+text("workspace.css")+"</style>")
page=out/"FADERA.html"
demo=json.loads(text("media/demo.json"))
audio=(app/"media"/demo["file"]).read_bytes()
config="<script>const DEMO="+json.dumps(demo,ensure_ascii=False,separators=(",",":"))+";</script>"
web_html=html.replace("<!-- DEMO DATA -->",config)
offline_audio='<script type="application/octet-stream" id="demoBytes">'+base64.b64encode(audio).decode("ascii")+"</script>"
page.write_text(web_html.replace(config,config+offline_audio),encoding="utf-8")
archive=out/f"FADERA-{version}.zip"
with ZipFile(archive,"w",ZIP_DEFLATED) as z:
    z.write(page,page.name)
    z.write(app/"README.md","README.md")
    z.write(app/"SOURCES.md","SOURCES.md")
    z.write(app/"RESULTS.md","RESULTS.md")
with ZipFile(archive) as z:
    assert z.testzip() is None and z.read(page.name)==page.read_bytes()
print(page,hashlib.sha256(archive.read_bytes()).hexdigest())
with ZipFile(out/"FADERA-web.zip","w",ZIP_DEFLATED) as z:
    z.writestr("index.html",web_html.encode("utf-8"))
    z.writestr("media/"+demo["file"],audio)
