"""grade_in.json: PLAIN (old), VPU6-3000 (test24's X answers) and VPU6-2500 (Z), labelled 1-3 in shuffled order. Old two re-marked = drift check."""
import json, random
BT = 'C:/Users/liu98/Documents/vpu-public/blind_tests'
S = json.load(open('SECRET.json')); random.seed(2727); items, gmap = [], {}
for c, n in sorted(S['clips'].items()):
    t, k = n.split('-'); qs = json.load(open(f'{BT}/test{t}/c{k}.json', encoding='utf-8'))
    X = json.load(open(f'../test24/ans/X_{c}.json', encoding='utf-8'))['answers']; Z = json.load(open(f'ans/V_{c}.json', encoding='utf-8'))['answers']; Wf = json.load(open(f'../test26/ans/W_{c}.json', encoding='utf-8'))['answers']
    for i, q in enumerate(qs):
        a = {'PLAIN': q['answers']['PLAIN']['answer'], 'X': X[i], 'V': Z[i], 'W': Wf[i]}; p = list(a); random.shuffle(p); iid = f'{c}-q{i+1}'
        items.append({'id': iid, 'question': q['question'], 'key': q['key'], 'accept': q.get('accept', ''), 'answers': {str(j+1): a[x] for j, x in enumerate(p)}}); gmap[iid] = {str(j+1): x for j, x in enumerate(p)}
random.shuffle(items); json.dump(items, open('grade_in.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0); json.dump(gmap, open('gmap_SECRET.json', 'w')); print(len(items))
