"""A tiny local web playground for SemaLingua — encode / decode fields.

Stdlib only (http.server), backed by the real Codec (one source of truth, no
logic duplicated in JS). Launch via `python3 -m semalingua serve`.
Binds 127.0.0.1 by default (house style: never 0.0.0.0).
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from semalingua.codec import Codec

_CODEC: Codec | None = None


def _codec() -> Codec:
    assert _CODEC is not None
    return _CODEC


def _lexicon_payload() -> dict:
    r = _codec().r
    reg_names = {"sema": "SemaGlyph", "anima": "AnimaGlyph", "luma": "LumaGlyph"}
    groups = []
    for reg in ("sema", "anima", "luma"):
        groups.append({
            "title": reg_names[reg],
            "items": [{"glyph": a.glyph, "code": a.code, "meaning": a.meaning}
                      for a in sorted(r.of(reg), key=lambda a: a.id)],
        })
    groups.append({"title": "Relations", "items": [
        {"glyph": x.glyph, "code": x.code, "meaning": x.connective} for x in r.relations]})
    groups.append({"title": "Operators", "items": [
        {"glyph": x.glyph, "code": x.code, "meaning": x.template} for x in r.operators]})
    groups.append({"title": "Agents", "items": [
        {"glyph": x.glyph, "code": x.code, "meaning": x.name}
        for x in r.referents if x.namespace == "agent"]})
    groups.append({"title": "Cast", "items": [
        {"glyph": x.glyph, "code": x.code, "meaning": x.name}
        for x in r.referents if x.namespace == "cast"]})
    return {"groups": groups}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # quiet
        pass

    def _send(self, body: bytes, ctype: str, code: int = 200):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code: int = 200):
        self._send(json.dumps(obj).encode("utf-8"), "application/json; charset=utf-8", code)

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        try:
            if u.path == "/":
                self._send(INDEX_HTML.encode("utf-8"), "text/html; charset=utf-8")
            elif u.path == "/api/encode":
                text = (q.get("text") or [""])[0]
                form = (q.get("form") or ["glyph"])[0]
                self._json({"result": _codec().encode(text, form=form)})
            elif u.path == "/api/decode":
                text = (q.get("text") or [""])[0]
                self._json({"result": _codec().decode(text)})
            elif u.path == "/api/lexicon":
                self._json(_lexicon_payload())
            else:
                self._json({"error": "not found"}, 404)
        except Exception as e:  # noqa
            self._json({"error": f"{type(e).__name__}: {e}"}, 500)


def serve(port: int = 8765, host: str = "127.0.0.1", registers_path: str | None = None) -> int:
    global _CODEC
    _CODEC = Codec(registers_path=registers_path)
    httpd = ThreadingHTTPServer((host, port), Handler)
    print(f"SemaLingua playground → http://{host}:{port}  (Ctrl-C to stop)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        httpd.server_close()
    return 0


INDEX_HTML = r"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>SemaLingua — playground</title>
<style>
  :root{ --bg:#080b12; --panel:#0f1420; --line:#222c3e; --ink:#edece6; --dim:#8a93a6;
         --sema:#e8a23d; --anima:#d98aa8; --luma:#5b9bd5; --gold:#f0c75e; }
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 Georgia,serif;padding:28px}
  h1{font-size:26px;margin:0;letter-spacing:2px}
  .sub{color:var(--dim);font-size:13px;margin:4px 0 22px}
  .grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}
  @media(max-width:760px){.grid{grid-template-columns:1fr}}
  .card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:16px}
  .card h2{font-size:14px;margin:0 0 10px;letter-spacing:1px;color:var(--dim);font-weight:normal;text-transform:uppercase}
  textarea{width:100%;min-height:84px;background:#070a10;color:var(--ink);border:1px solid var(--line);
           border-radius:7px;padding:10px;font:20px/1.5 Georgia,serif;resize:vertical}
  .out{margin-top:10px;min-height:48px;background:#070a10;border:1px dashed var(--line);border-radius:7px;
       padding:10px 12px;font-size:22px;color:var(--gold);word-break:break-word}
  .out.meaning{font-size:16px;color:var(--ink)}
  .row{display:flex;gap:14px;align-items:center;margin-top:8px;color:var(--dim);font-size:13px}
  label{cursor:pointer} button{cursor:pointer}
  .mini{background:transparent;border:1px solid var(--line);color:var(--dim);border-radius:6px;padding:4px 9px;font-size:12px}
  .mini:hover{color:var(--ink);border-color:var(--dim)}
  .palette{margin-top:22px}
  .pgroup{margin-bottom:14px}
  .ptitle{font-size:12px;color:var(--dim);letter-spacing:1px;text-transform:uppercase;margin-bottom:6px}
  .gly{display:inline-block;font-size:22px;padding:6px 9px;margin:3px;background:#070a10;border:1px solid var(--line);
       border-radius:7px;cursor:pointer}
  .gly:hover{border-color:var(--gold)}
  .pgroup[data-r="SemaGlyph"] .ptitle{color:var(--sema)}
  .pgroup[data-r="AnimaGlyph"] .ptitle{color:var(--anima)}
  .pgroup[data-r="LumaGlyph"] .ptitle{color:var(--luma)}
</style></head><body>
  <h1>SemaLingua</h1>
  <div class="sub">encode meaning → glyphs · decode glyphs → meaning · deterministic, human-readable, not obfuscation</div>

  <div class="grid">
    <div class="card">
      <h2>Encode — text → SemaLingua</h2>
      <textarea id="encIn" placeholder="e.g. blocked becomes restored, i trust you">blocked becomes restored</textarea>
      <div class="row">
        <label><input type="radio" name="form" value="glyph" checked> glyph</label>
        <label><input type="radio" name="form" value="code"> code</label>
        <button class="mini" id="toDecode">↓ send to decoder</button>
      </div>
      <div class="out" id="encOut"></div>
    </div>

    <div class="card">
      <h2>Decode — SemaLingua → meaning</h2>
      <textarea id="decIn" placeholder="e.g. 🌌 ⊳ ◉ ⊳ ☕   ·   ⛔ → ✅   ·   ◂ ¬ ✅">🌌 ⊳ ◉ ⊳ ☕</textarea>
      <div class="out meaning" id="decOut"></div>
    </div>
  </div>

  <div class="palette" id="palette"></div>

<script>
const $=s=>document.querySelector(s);
const debounce=(f,ms=140)=>{let t;return(...a)=>{clearTimeout(t);t=setTimeout(()=>f(...a),ms)}};
async function api(p,params){const u=new URL(p,location.origin);Object.entries(params).forEach(([k,v])=>u.searchParams.set(k,v));
  const r=await fetch(u);return r.json();}
const form=()=>document.querySelector('input[name=form]:checked').value;

const doEncode=debounce(async()=>{const r=await api('/api/encode',{text:$('#encIn').value,form:form()});$('#encOut').textContent=r.result||r.error||'';});
const doDecode=debounce(async()=>{const r=await api('/api/decode',{text:$('#decIn').value});$('#decOut').textContent=r.result||r.error||'';});

$('#encIn').addEventListener('input',doEncode);
$('#decIn').addEventListener('input',doDecode);
document.querySelectorAll('input[name=form]').forEach(el=>el.addEventListener('change',doEncode));
$('#toDecode').addEventListener('click',()=>{$('#decIn').value=$('#encOut').textContent;doDecode();});

let lastField=$('#decIn');
[$('#encIn'),$('#decIn')].forEach(t=>t.addEventListener('focus',()=>lastField=t));

(async()=>{
  const lex=await api('/api/lexicon',{});const p=$('#palette');
  lex.groups.forEach(g=>{const d=document.createElement('div');d.className='pgroup';d.dataset.r=g.title;
    d.innerHTML='<div class="ptitle">'+g.title+'</div>';
    g.items.forEach(it=>{const b=document.createElement('span');b.className='gly';b.textContent=it.glyph;
      b.title=it.code+' — '+it.meaning;
      b.onclick=()=>{const f=lastField;f.value+=(f.value&&!f.value.endsWith(' ')?' ':'')+it.glyph;
        (f.id==='encIn'?doEncode:doDecode)();f.focus();};
      d.appendChild(b);});
    p.appendChild(d);});
})();
doEncode();doDecode();
</script>
</body></html>"""
