from pathlib import Path
import sys,json,time,random,urllib.request as u,urllib.error,os
sys.path.insert(0,str(Path(os.environ['BASALT_HOME'])/'tools'))
import tokenizer,model_file
m=model_file.ModelFile(str(Path(__file__).resolve().parents[1]/'Agent-Venus-35BA3B-Heretic-max-STQ-2.5.basalt'))
k=json.loads(m.read('meta'))['gguf_kv']
tok=tokenizer.Tokenizer(*[k['tokenizer.ggml.'+n] for n in ('tokens','merges','token_type','pre')])
def api(path,data=None):
 try:
  with u.urlopen(u.Request('http://127.0.0.1:8080/v1/'+path,json.dumps(data).encode() if data else None,{'Content-Type':'application/json'}),timeout=2400) as r:return json.load(r)
 except urllib.error.HTTPError as e:print(e.read()[:350]);raise
model=api('models')['data'][0]
print(model['status'],model['context_length'],flush=True)
assert model['context_length']==409600
rng=random.Random(42)
sites='Madrid London Chicago Berlin Paris Delhi Tokyo Milan Seoul Lisbon Boston Cairo Sydney'.split()
items='apples pens shoes boxes cups cables tables boards lamps lights batteries books'.split()
lines=['Special archive entry: the secret code for the silver lighthouse is WILLOW-7391.\n']
for i in range(31000):
 lines.append(f"Warehouse {i}: {rng.choice(sites)} received {rng.randrange(10,990)} {rng.choice(items)} on day {rng.randrange(1,365)}.\n")
ids=tok.encode(''.join(lines))
assert len(ids)>401000
for n in map(int,sys.argv[1:]):
 pr=tok.decode(ids[:n])+'\nEnd of archive. First give the secret code for the silver lighthouse. Then write a 250-word guide to managing warehouse inventory and handling damaged items.'
 print('starting',n,time.ctime(),flush=True);t=time.monotonic()
 r=api('chat/completions',dict(model=model['id'],messages=[dict(role='user',content=pr)],temperature=0,max_tokens=256,chat_template_kwargs={'enable_thinking':False}))
 a=r['choices'][0]['message']['content'] or ''
 print(r['usage']['prompt_tokens'],r['usage']['completion_tokens'],round(time.monotonic()-t,2),repr(a[:72]),'WILLOW-7391' in a,flush=True)
