import json,glob,random,sys
L=lambda p:json.load(open(p,encoding='utf-8'))
W=lambda p,x:json.dump(x,open(p,'w',encoding='utf-8'),indent=1,ensure_ascii=False)
NAME={'K':'PLAIN','M':'VPU5'}
keys=[L(p) for p in sorted(glob.glob('key/*.json'))]
if sys.argv[1]=='q':
    for k in keys: W(f"q/{k['clip']}.json",{'clip':k['clip'],'questions':[{'q':q['q']} for q in k['questions']]})
    print(len(keys),'clips',sum(len(k['questions']) for k in keys),'questions')
if sys.argv[1]=='grade':
    random.seed(23); items=[];gm={}
    for k in keys:
        a={c:L(f"ans/{c}_{k['clip']}.json")['answers'] for c in 'KM'}
        for c in a: assert len(a[c])==len(k['questions']),(k['clip'],c,len(a[c]))
        for i,q in enumerate(k['questions']):
            o=['K','M']; random.shuffle(o); id=f"{k['clip']}#{i}"; gm[id]=o
            items.append({'id':id,'question':q['q'],'key':q['answer'],'accept':q.get('accept',''),'answers':{str(j+1):a[c][i] for j,c in enumerate(o)}})
    random.shuffle(items); W('grade_in.json',items); W('gmap_SECRET.json',gm); print(len(items),'items')
if sys.argv[1]=='publish':
    gm=L('gmap_SECRET.json'); g={r['id']:r['marks'] for r in L('grade_out.json')}; assert set(g)==set(gm)
    import os; D='C:/Users/liu98/Documents/vpu-public/blind_tests/test23/'; os.makedirs(D,exist_ok=True)
    for k in keys:
        a={c:L(f"ans/{c}_{k['clip']}.json")['answers'] for c in 'KM'}; out=[]
        for i,q in enumerate(k['questions']):
            id=f"{k['clip']}#{i}"
            out.append({'question':q['q'],'type':q['type'],'key':q['answer'],'accept':q.get('accept',''),'answers':{NAME[c]:{'answer':a[c][i],'mark':g[id][str(gm[id].index(c)+1)]} for c in 'KM'}})
        open(D+k['clip']+'.json','w',encoding='utf-8',newline='\n').write(json.dumps(out,indent=1,ensure_ascii=False)+'\n')
