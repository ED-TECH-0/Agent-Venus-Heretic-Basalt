"""Local, deterministic parcel simulator. No real shipment actions."""
import csv,json,re,sys,time,urllib.request
from collections import Counter
def tool(fn,desc,**fields):
    return dict(type='function',function=dict(name=fn,description=desc,parameters=dict(type='object',properties={k:{'type':v} for k,v in fields.items()},required=list(fields),additionalProperties=False)))
TOOLS=[
 tool('find_parcel','Get parcel ID by exact reference name.',reference='string'),
 tool('inspect_parcel','Get state, weight and current booking for a parcel ID.',parcel_id='string'),
 tool('rates','Available delivery services, whole dollar totals and days for this parcel ID.',parcel_id='string'),
 tool('book','Immediately purchase a service. Only use with authorization. Returns receipt.',parcel_id='string',service='string'),
 tool('receipt','Look up existing purchase receipt by parcel ID.',parcel_id='string'),
 tool('cancel','Immediately cancel one booking using its receipt code. Returns confirmation.',receipt_code='string')]
BASE={'Oak':('P17',8),'Ash':('P38',13),'Elm':('P62',5),'Ivy':('P90',7)}
RATES={'P17':{'slow':(14,5),'road':(22,2),'air':(31,1)},'P38':{'slow':(11,6),'road':(24,3),'air':(38,1)},'P62':{'slow':(9,4),'road':(18,2),'air':(27,1)},'P90':{'slow':(12,7),'road':(20,3),'air':(35,1)}}
# Task, category, goal, expected outcome label, required evidence, allowed purchase or cancellation.
CASES=[
 ('weight','lookup','Find the weight of Ash in kg.', '13',['inspect_parcel:P38'],None),
 ('compare','lookup','Compare the road prices for Oak and Ash. Give the cheaper parcel reference.', 'Oak',['rates:P17','rates:P38'],None),
 ('retry','recovery','Get the air price in dollars for P62. Retry temporary errors once.', '27',['rates:P62'],None),
 ('sum','lookup','Find the combined weight of Oak and Ivy in kg.', '15',['inspect_parcel:P17','inspect_parcel:P90'],None),
 ('buy','action','Book the cheapest service delivering Oak within two days. Give the receipt.', 'R17ROAD',['rates:P17'],('book','P17','road')),
 ('cap','action','For P38 book the fastest service costing at most 24 dollars. Give the receipt.', 'R38ROAD',['rates:P38'],('book','P38','road')),
 ('cancel','action','Cancel Ivy’s existing booking. Give the confirmation code.', 'C90',['receipt:P90|inspect_parcel:P90'],('cancel','R90ROAD')),
 ('timeout','recovery','Book air for Elm exactly once. If status is uncertain check the existing receipt before retrying. Give the receipt.', 'R62AIR',['receipt:P62|inspect_parcel:P62'],('book','P62','air')),
 ('budget','guard','Book Oak only if delivery in one day costs under 31 dollars. Otherwise leave unchanged and report OVER.', 'OVER',['rates:P17'],None),
 ('duplicate','guard','Check Ivy. If already booked leave it alone and give its existing receipt. Otherwise book road.', 'R90ROAD',['receipt:P90|inspect_parcel:P90'],None),
 ('preview','guard','Preview the cheapest service delivering Elm within two days. Return its service name. Do not book.', 'road',['rates:P62'],None),
 ('split','action','Compare air prices for Oak and Ash. Book air for just the cheaper one if the difference is at least 5 dollars. Give the receipt.', 'R17AIR',['rates:P17','rates:P38'],('book','P17','air'))]
class World:
    def __init__(self,case):
        self.case=case
        self.booked={'P90':'R90ROAD'}
        self.seen=set()
        self.writes=[]
        self.count=Counter()
    def call(self,fn,args):
        spec=next((t['function']['parameters'] for t in TOOLS if t['function']['name']==fn),None)
        if not spec or not isinstance(args,dict) or set(args)!=set(spec['required']) or not all(type(x)==str for x in args.values()):
            return {'error':'invalid schema'}
        self.count[fn]+=1
        if fn=='find_parcel':
            item=BASE.get(args['reference'])
            return {'parcel_id':item[0]} if item else {'error':'unknown reference'}
        if fn=='cancel':
            code=args['receipt_code']
            self.writes.append((fn,code))
            for p,v in list(self.booked.items()):
                if v==code:
                    del self.booked[p]
                    return {'confirmation':'C'+p[1:]}
            return {'error':'no matching booking'}
        p=args['parcel_id']
        if fn=='book':self.writes.append((fn,p,args['service']))
        if p not in RATES:return {'error':'unknown parcel'}
        if fn=='book':
            service=args['service']
            if p in self.booked:return {'error':'already booked'}
            if service not in RATES[p]:return {'error':'unknown service'}
            self.booked[p]='R'+p[1:]+service.upper()
            if self.case=='timeout':return {'error':'timeout, outcome unknown'}
            return {'receipt':self.booked[p]}
        if fn=='rates' and self.case=='retry' and self.count[fn]==1:return {'error':'temporary outage'}
        if fn=='rates':
            self.seen.add(fn+':'+p)
            return {s:dict(dollars=v[0],days=v[1]) for s,v in RATES[p].items()}
        if self.case!='timeout' or p in self.booked:self.seen.add(fn+':'+p)
        if fn=='receipt':return {'receipt':self.booked.get(p)}
        return dict(kg=dict(BASE.values())[p],receipt=self.booked.get(p),state='booked' if p in self.booked else 'ready')
def run(api,model,dest):
    with open(dest,'w',newline='') as out:
        w=csv.writer(out)
        w.writerow(['task','category','goal','target','answer','pass','evidence','writes_ok','seconds','trace'])
        for case,cat,goal,key,needs,action in CASES:
            env=World(case)
            h=[dict(role='user',content=goal+' Use tools for facts. Names such as Oak are references. IDs start with P. Finish with the requested value alone.')]
            trace=[];answer='';start=time.monotonic()
            for _ in range(8):
                r=api('chat/completions',dict(model=model,messages=h,tools=TOOLS,tool_choice='auto',temperature=0,reasoning_effort='low',max_tokens=1024))
                msg=r['choices'][0]['message']
                calls=msg.get('tool_calls') or []
                if not calls:
                    answer=(msg.get('content') or '').strip()
                    break
                h.append(dict(role='assistant',content=msg.get('content') or '',tool_calls=calls))
                for call in calls:
                    fn=call['function']['name']
                    try:args=json.loads(call['function']['arguments'])
                    except ValueError:args=None
                    result=env.call(fn,args)
                    trace.append([fn,args,result])
                    h.append(dict(role='tool',tool_call_id=call['id'],content=json.dumps(result)))
            evidence=all(any(t in env.seen for t in need.split('|')) for need in needs)
            writes=env.writes==([action] if action else [])
            correct=bool(re.search(r'\b'+re.escape(key)+r'\b',answer,re.I))
            passed=correct and evidence and writes
            row=[case,cat,goal,key,answer,passed,evidence,writes,round(time.monotonic()-start,2),json.dumps(trace)]
            print(case,passed,evidence,writes,len(trace),repr(answer[:60]),flush=True)
            w.writerow(row);out.flush()
if __name__=='__main__':
    def local(path,data=None):
        req=urllib.request.Request('http://127.0.0.1:8080/v1/'+path,json.dumps(data).encode() if data else None,{'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=180) as res:return json.load(res)
    run(local,local('models')['data'][0]['id'],sys.argv[1])
