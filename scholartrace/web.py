"""Optional local browser UI. Bind to loopback; not a public multi-user service."""
import base64
import binascii
import os
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from .store import Library
from .writing import draft, markdown
from .retrieval import retrieve
from .discovery import search_crossref, search_openalex

app = FastAPI(title='ScholarTrace', version='0.1.0')

class Import(BaseModel):
    name: str = Field(min_length=1, max_length=250)
    data: str = Field(max_length=35_000_000)
    title: str | None = Field(default=None, max_length=500)

class Query(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    use_llm: bool = False
    top_k: int = Field(default=6, ge=1, le=20)

class Discover(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    provider: str = 'crossref'


def db():
    return Library(os.environ.get('SCHOLARTRACE_DB', 'scholartrace.sqlite'))

@app.get('/api/library')
def library():
    with db() as lib: return lib.sources()

@app.post('/api/import')
def ingest(body: Import):
    try:
        data = base64.b64decode(body.data, validate=True)
        with db() as lib: return {'id': lib.ingest_bytes(body.name, data, body.title)}
    except (ValueError, UnicodeError, binascii.Error) as exc:
        raise HTTPException(400, 'Invalid or unsupported document') from exc
    except Exception as exc:
        raise HTTPException(400, 'Document extraction failed') from exc

@app.post('/api/discover')
def discover(body: Discover):
    try:
        if body.provider == 'crossref': return search_crossref(body.query)
        if body.provider == 'openalex': return search_openalex(body.query)
        raise HTTPException(400, 'Unknown provider')
    except HTTPException: raise
    except Exception as exc: raise HTTPException(502, 'External metadata search failed') from exc

@app.post('/api/retrieve')
def search(body: Query):
    with db() as lib: return [e.to_dict() for e in retrieve(lib, body.query, body.top_k)]

@app.post('/api/draft')
def write(body: Query):
    try:
        with db() as lib:
            report = draft(lib, body.query, body.top_k, body.use_llm)
            return {'report': report, 'markdown': markdown(report, lib)}
    except Exception as exc:
        raise HTTPException(400, 'Draft failed; check evidence or configured LLM') from exc

@app.get('/', response_class=HTMLResponse)
def home():
    return '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ScholarTrace</title><style>
    *{box-sizing:border-box}body{margin:0;background:#f4f5f7;color:#152236;font:15px system-ui,sans-serif}header{background:#10253d;color:#fff;padding:28px max(20px,calc((100% - 1000px)/2));}header h1{margin:0 0 6px}header p{margin:0;color:#c8d7e6}main{max-width:1000px;margin:24px auto;padding:0 16px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}section{background:white;border:1px solid #d8e0e8;border-radius:10px;padding:18px;margin-bottom:16px}h2{font-size:19px;margin:0 0 12px}input,textarea,select,button{font:inherit}input[type=text],textarea,select{width:100%;padding:9px;border:1px solid #b8c6d3;border-radius:5px;margin:5px 0 9px}button{background:#174d70;color:white;border:0;border-radius:6px;padding:9px 14px;cursor:pointer;margin:4px 4px 4px 0}button:disabled{opacity:.5}pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:550px;overflow:auto;background:#f0f4f8;padding:12px;border-radius:6px;line-height:1.5}.note{font-size:13px;color:#526476}label{display:block;margin:4px 0}footer{color:#526476;font-size:13px}@media(max-width:700px){.grid{grid-template-columns:1fr}}
    </style></head><body><header><h1>ScholarTrace</h1><p>Evidence-grounded academic research · local prototype v0.1</p></header><main><div class="grid"><section><h2>01 · Discover literature</h2><input id="discoverQ" type="text" placeholder="e.g. graph neural network clustering"><select id="provider"><option value="crossref">Crossref</option><option value="openalex">OpenAlex</option></select><button id="discover">Search metadata</button><p class="note">External API requests. Metadata is not full-text evidence.</p><pre id="discovery">No search yet.</pre></section><section><h2>02 · Local library</h2><input id="file" type="file" accept=".pdf,.txt,.md"><button id="import">Import document</button><button id="refresh">Refresh</button><p class="note">Import files you are allowed to use. Scanned PDFs need prior OCR.</p><pre id="library">Loading…</pre></section></div><section><h2>03 · Research and writing</h2><textarea id="query" rows="3" placeholder="Research question or writing request"></textarea><label><input id="llm" type="checkbox"> Use configured external LLM (sends retrieved source excerpts to that endpoint)</label><button id="retrieve">Retrieve evidence</button><button id="draft">Generate report</button><button id="download" disabled>Save Markdown</button><p class="note">Exact source matches are traceable; paraphrased claims require semantic review.</p><pre id="output">No report yet.</pre></section><footer>Local single-user prototype. No authentication or public deployment hardening.</footer></main><script>
    const $=id=>document.getElementById(id);let report='';
    async function call(path,body){const r=await fetch(path,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});const data=await r.json();if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Request failed');return data}
    async function run(target,fn){$(target).textContent='Working…';try{const v=await fn();$(target).textContent=typeof v==='string'?v:JSON.stringify(v,null,2)}catch(e){$(target).textContent=e.message}}
    $('discover').onclick=()=>run('discovery',()=>call('/api/discover',{query:$('discoverQ').value,provider:$('provider').value}));
    const refresh=()=>run('library',()=>call('/api/library'));$('refresh').onclick=refresh;refresh();
    $('import').onclick=()=>run('library',async()=>{const f=$('file').files[0];if(!f)throw Error('Choose a file first');if(f.size>25*1024*1024)throw Error('25 MiB limit');const bytes=new Uint8Array(await f.arrayBuffer());let s='';for(let i=0;i<bytes.length;i+=8192)s+=String.fromCharCode(...bytes.subarray(i,i+8192));await call('/api/import',{name:f.name,data:btoa(s)});return call('/api/library')});
    $('retrieve').onclick=()=>run('output',()=>call('/api/retrieve',{query:$('query').value}));
    $('draft').onclick=()=>{report='';$('download').disabled=true;run('output',async()=>{const r=await call('/api/draft',{query:$('query').value,use_llm:$('llm').checked});report=r.markdown;$('download').disabled=false;return report})};
    $('download').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([report],{type:'text/markdown'}));a.download='research-report.md';a.click();URL.revokeObjectURL(a.href)};
    </script></body></html>'''
