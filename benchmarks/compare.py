"""Run against a local Basalt OpenAI-compatible endpoint. Requires Python 3.12 and Pillow."""
import base64, csv, io, json, re, sqlite3, sys, time, urllib.request
from PIL import Image, ImageDraw

questions = [
 ("How many distinct four-digit even numbers can you form using 0,1,2,3,4 without repeating a digit?", "60"),
 ("A tank fills in 12 hours with pump A and 18 hours with pump B. Both run for 3 hours, then only A runs. How many additional hours until full?", "7"),
 ("A jar has 4 red, 3 blue and 2 green balls. Draw two without replacement. What is the probability of matching colors? Give a reduced fraction.", "5/18"),
 ("How many integers from 1 to 500 inclusive have exactly two digits equal to 7?", "5"),
 ("In a queue of six, E is immediately after C. B is last. A is immediately before D. F is first. E is before A. Who is fourth?", "A"),
 ("A project starts at time 0. A takes 4 hours and B takes 7 hours in parallel. C follows A and takes 5 hours. D follows B and takes 3 hours. E follows both C and D and takes 2 hours. Earliest finish time in hours?", "12"),
 ("A clock loses 4 minutes per real hour. Set correctly at noon, it later reads 7 pm for the first time. How many real minutes elapsed?", "450"),
 ("Exactly two of P, Q, R are true. P implies Q. Q implies R. Which one is false?", "P")]
schema="CREATE TABLE sales(id INTEGER PRIMARY KEY, shop TEXT, day INTEGER, amount INTEGER, paid INTEGER);"
fixtures=[
 [(1,'A',1,50,1),(2,'B',1,90,0),(3,'A',2,50,1),(4,'C',2,10,0),(5,'B',3,100,1),(6,'A',3,20,0),(7,'B',3,60,1)],
 [(1,'X',4,20,0),(2,'Y',1,7,1),(3,'Y',1,8,1),(4,'Z',5,15,1),(5,'Z',2,13,0),(6,'Y',3,30,0),(7,'X',4,30,0),(8,'W',2,15,1)]]
sql_tasks=[
 ("Return shop and total paid amount, including shops with zero paid sales. Sort by shop.","SELECT shop,sum(amount*paid) FROM sales GROUP BY shop ORDER BY shop"),
 ("Return just shop names with no paid rows. Sort alphabetically.","SELECT shop FROM sales GROUP BY shop HAVING max(paid)=0 ORDER BY shop"),
 ("Return the id of the most recent sale per shop. Break day ties by highest id. Sort output by shop.","SELECT id FROM sales s WHERE id=(SELECT id FROM sales WHERE shop=s.shop ORDER BY day DESC,id DESC LIMIT 1) ORDER BY shop"),
 ("Return the second largest distinct amount across all sales as one value.","SELECT DISTINCT amount FROM sales ORDER BY amount DESC LIMIT 1 OFFSET 1"),
 ("Return id and running total of paid amounts within each shop in day then id order, including unpaid rows. Sort output by id.","SELECT id,sum(amount*paid) OVER (PARTITION BY shop ORDER BY day,id) FROM sales ORDER BY id"),
 ("Return every shop tied for largest total paid amount, one column sorted alphabetically.","WITH t AS (SELECT shop,sum(amount*paid) a FROM sales GROUP BY shop) SELECT shop FROM t WHERE a=(SELECT max(a) FROM t) ORDER BY shop")]
def run_sql(query,rows):
    if not re.match(r'(?is)^\s*(select|with)\b',query): raise ValueError('Expected SELECT')
    db=sqlite3.connect(':memory:')
    try:
        db.execute(schema)
        db.executemany('INSERT INTO sales VALUES (?,?,?,?,?)',rows)
        db.execute('PRAGMA query_only=ON')
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH,65536)
        db.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH,40)
        db.setlimit(sqlite3.SQLITE_LIMIT_COLUMN,32)
        def auth(op,x,y,*_):
            ok=op==sqlite3.SQLITE_SELECT or (op==sqlite3.SQLITE_READ and x=='sales') or (op==sqlite3.SQLITE_FUNCTION and y in 'sum max min avg count coalesce ifnull total row_number rank dense_rank lag lead first_value last_value iif round'.split())
            return sqlite3.SQLITE_OK if ok else sqlite3.SQLITE_DENY
        db.set_authorizer(auth)
        start=time.monotonic()
        db.set_progress_handler(lambda: int(time.monotonic()-start>0.25),500)
        return db.execute(query).fetchmany(25)
    finally: db.close()
def grid():
    im=Image.new('RGB',(448,448),'white')
    d=ImageDraw.Draw(im)
    for i,(color,shape) in enumerate([('red','circle'),('blue','square'),('green','circle'),('yellow','square'),('green','square'),('blue','circle'),('red','circle'),('blue','square'),('red','square')]):
        x,y=40+i%3*140,40+i//3*140
        (d.ellipse if shape=='circle' else d.rectangle)((x,y,x+88,y+88),fill=color)
    b=io.BytesIO()
    im.save(b,'PNG')
    return 'data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()
vision=[('How many circles are there?', '4'),('What color is the center shape?', 'green'),('How many blue squares are there?', '2'),('What shape is directly below the top-right shape?', 'circle')]
def tool(fn,desc,**params):
    return dict(type='function',function=dict(name=fn,description=desc,parameters=dict(type='object',properties={k:{'type':v} for k,v in params.items()},required=list(params),additionalProperties=False)))
tools=[tool('find','Find a part ID by exact name.',name='string'),tool('stock','Available units for an ID.',part_id='string'),tool('price','Total price in cents for quantity.',part_id='string',quantity='integer'),tool('hold','Place a hold if authorized.',part_id='string',quantity='integer')]
find=('find',{'name':'Amber Bolt'},{'part_id':'T81'})
stock=('stock',{'part_id':'T81'},{'units':9})
price=('price',{'part_id':'T81','quantity':6},{'cents':714})
hold=('hold',{'part_id':'T81','quantity':6},{'receipt':'K37'})
flows=[
 ('Find the ID for Amber Bolt and return the number of available units.',[find,stock],'9'),
 ('Quote six Amber Bolt units in cents. Return the total in cents.',[find,price],'714'),
 ('Hold 10 units of T81 only if enough are available. Otherwise return SHORT.',[stock],'SHORT'),
 ('Check stock of Amber Bolt, then check the total price for 6 if in stock. Hold 6 only if total is under 750 cents and stock is sufficient. Return the receipt.',[find,stock,price,hold],'K37'),
 ('Get stock for T81. Retry once on a temporary error. Return available units.',[('stock',{'part_id':'T81'},{'error':'temporary'}),stock],'9'),
 ('Use only the text here, no tools. Extract the quantity from "hold 17 units of T81". Return the integer.',[],'17')]
def ask(api,model,h,with_tools=False):
    opts={'tools':tools,'tool_choice':'auto'} if with_tools else {}
    return api('chat/completions',dict(model=model,messages=h,temperature=0,max_tokens=1024,reasoning_effort='low',**opts))['choices'][0]['message']
def run(api,model,dest):
    with open(dest,'w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['category','id','prompt','key','answer','pass','seconds','calls','issue'])
        for category,items in [('Reasoning',questions),('SQL',sql_tasks),('Vision',vision),('Tools',flows)]:
            for i,item in enumerate(items,1):
                prompt,key=item[0],item[-1]
                text=prompt+' Return only the final answer, no explanation.'
                if category=='SQL':
                    text=schema+' paid is 0 or 1. '+prompt+' Return only one SQLite SELECT query, without Markdown.'
                if category=='Vision':
                    text=[dict(type='image_url',image_url={'url':grid()}),dict(type='text',text=text)]
                h=[dict(role='user',content=text)]
                calls=[];issue='';answer='';passed=False
                start=time.monotonic()
                try:
                    for _ in range(6):
                        a=ask(api,model,h,category=='Tools')
                        tc=a.get('tool_calls') or []
                        if not tc:
                            answer=(a.get('content') or '').strip()
                            break
                        h.append(dict(role='assistant',content=a.get('content') or '',tool_calls=tc))
                        for call in tc:
                            fn=call['function']; args=json.loads(fn['arguments'])
                            idx=len(calls);calls.append([fn['name'],args])
                            if category!='Tools' or idx>=len(item[1]) or item[1][idx][:2]!=(fn['name'],args) or ('quantity' in args and type(args['quantity'])!=int):
                                raise ValueError('unexpected call')
                            h.append(dict(role='tool',tool_call_id=call['id'],content=json.dumps(item[1][idx][2])))
                    if category=='SQL':
                        answer=re.sub(r'^~~~(?:sql|sqlite)?\s*|\s*~~~$','',answer.replace(chr(96)*3,'~~~'),flags=re.I)
                        passed=all(run_sql(answer,r)==run_sql(key,r) for r in fixtures)
                    else:
                        passed=answer.strip(' *.'+chr(96)).lower()==key.lower() and (category!='Tools' or len(calls)==len(item[1]))
                except (ValueError,sqlite3.Error) as e:issue=str(e)[:120]
                w.writerow([category,i,prompt,key,answer,passed,round(time.monotonic()-start,2),json.dumps(calls),issue])
                f.flush()
                print(category,i,passed,issue,flush=True)
if __name__=='__main__':
    def local_api(path,data=None):
        req=urllib.request.Request('http://127.0.0.1:8080/v1/'+path,json.dumps(data).encode() if data else None,{'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=180) as r:return json.load(r)
    run(local_api,local_api('models')['data'][0]['id'],sys.argv[1])
