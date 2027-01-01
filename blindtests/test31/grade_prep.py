"""grade_in.json: PLAIN, X (test24 VPU6-3000), W (test26 fixes, 124) and U (bursts, test28) and V (speech+camera), shuffled 1-5. Old three re-marked = drift check."""
import json, random
BT = 'C:/Users/liu98/Documents/vpu-public/blind_tests'
S = json.load(open('SECRET.json')); random.seed(3131); items, gmap = [], {}
for c, n in sorted(S['clips'].items()):
    t, k = n.split('-'); qs = json.load(open(f'{BT}/test{t}/c{k}.json', encoding='utf-8'))
    X = json.load(open(f'../test24/ans/X_{c}.json', encoding='utf-8'))['answers']; Z = json.load(open(f'../test28/ans/U_{c}.json', encoding='utf-8'))['answers']; Cc = json.load(open(f'ans/C_{c}.json', encoding='utf-8'))['answers']; Vv = json.load(open(f'../test30/ans/V_{c}.json', encoding='utf-8'))['answers']; Wf = json.load(open(f'../test26/ans/W_{c}.json', encoding='utf-8'))['answers']
    for i, q in enumerate(qs):
        a = {'PLAIN': q['answers']['PLAIN']['answer'], 'X': X[i], 'U': Z[i], 'W': Wf[i], 'V': Vv[i], 'C': Cc[i]}; p = list(a); random.shuffle(p); iid = f'{c}-q{i+1}'
        items.append({'id': iid, 'question': q['question'], 'key': q['key'], 'accept': q.get('accept', ''), 'answers': {str(j+1): a[x] for j, x in enumerate(p)}}); gmap[iid] = {str(j+1): x for j, x in enumerate(p)}
random.shuffle(items); json.dump(items, open('grade_in.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0); json.dump(gmap, open('gmap_SECRET.json', 'w')); print(len(items))
