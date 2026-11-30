from pathlib import Path
import hashlib,json,re,sys
p=Path(sys.argv[1])
h=lambda b:hashlib.sha256(b).hexdigest()
def replace_once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new,1)
m=json.loads((p/'release-manifest.json').read_text())
assert all(h((p/name).read_bytes())==value for name,value in m.items())
app=(p/'app.mjs').read_text()
assert h((p/'app.mjs').read_bytes())=='fe562bfa2a4714470b42c1db9146dd6f7ca72b2bba83c6dbfa42d3bf5d6204bd'
fn=r"""// A set of transport parts represents exactly one book; never alter the saved format.
function selectedBook(files){
  const list=Array.from(files);
  if(!list.length)throw Error('教材ファイルを指定してください');
  const parse=f=>/^(.+\.epbook)\.part([0-9]{2,6})$/i.exec(f.name);
  if(list.length===1){if(parse(list[0]))throw Error('分割教材は同じ1冊分の全ファイルを選択してください');return list[0]}
  const parts=list.map(f=>({f,m:parse(f)}));
  if(parts.some(x=>!x.m||!x.f.size))throw Error('通常の教材は1冊ずつ、分割教材は同じ1冊分だけ選択してください');
  const prefix=parts[0].m[1];
  if(parts.some(x=>x.m[1]!==prefix))throw Error('異なる教材の分割ファイルが混在しています');
  parts.sort((a,b)=>Number(a.m[2])-Number(b.m[2]));
  if(parts.some((x,i)=>Number(x.m[2])!==i+1))throw Error('分割ファイルの不足または重複があります');
  return new Blob(parts.map(x=>x.f),{type:'application/octet-stream'});
}
"""
app=replace_once(app,"$('import').onclick=()=>run(async()=>{const f=$('file').files[0];if(!f)throw Error('教材ファイルを指定してください');",fn+"$('import').onclick=()=>run(async()=>{const f=selectedBook($('file').files);")
(p/'app.mjs').write_text(app,encoding='utf-8')
idx=(p/'index.html').read_text()
idx=replace_once(idx,'<input type="file" accept=".epbook" id="file" aria-label="教材ファイル">','<input type="file" multiple id="file" aria-label="教材ファイル"><p class="muted">通常は1冊1ファイル。分割教材は同じ1冊分の全ファイルをまとめて選択してください。</p>')
(p/'index.html').write_text(idx,encoding='utf-8')
m={name:h((p/name).read_bytes()) for name in m}
manifest=json.dumps(m,separators=(',',':'))
(p/'release-manifest.json').write_text(manifest+'\n')
sw=(p/'sw.js').read_text()
sw=replace_once(sw,"const CACHE='english-pwa-v08-release-20261130';","const CACHE='english-pwa-v08-release-20261130-rc2';")
sw=replace_once(sw,'/^english-pwa-v0[234567]-release-/','/^english-pwa-v0[2345678]-release-/')
sw,count=re.subn(r'(?<=/\*HASHES\*/)\{[^}]*\}',lambda _:manifest,sw,count=1)
assert count==1
(p/'sw.js').write_text(sw,encoding='utf-8')
assert all(h((p/name).read_bytes())==value for name,value in m.items())
print('PASS RC2 multipart patch / release hashes')
