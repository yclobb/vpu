"""grade_in.json: each question with key + accept and 4 answers labelled 1-4 in shuffled order: PLAIN and VPU5 (old answers, regraded
alongside to catch grader drift), X and Y (new). gmap_SECRET.json holds which label is which."""
import json, random
BT = 'C:/Users/liu98/Documents/vpu-public/blind_tests'
S = json.load(open('SECRET.json')); random.seed(2424); items, gmap = [], {}
for c, n in sorted(S['clips'].items()):
    t, k = n.split('-'); qs = json.load(open(f'{BT}/test{t}/c{k}.json', encoding='utf-8'))
    new = {X: json.load(open(f'ans/{X}_{c}.json', encoding='utf-8'))['answers'] for X in ('X', 'Y')}
    for i, q in enumerate(qs):
        a = {'PLAIN': q['answers']['PLAIN']['answer'], 'VPU5': q['answers']['VPU5']['answer'], 'X': new['X'][i], 'Y': new['Y'][i]}
        packs = list(a); random.shuffle(packs); iid = f'{c}-q{i+1}'
        items.append({'id': iid, 'question': q['question'], 'key': q['key'], 'accept': q.get('accept', ''), 'answers': {str(j+1): a[p] for j, p in enumerate(packs)}})
        gmap[iid] = {str(j+1): p for j, p in enumerate(packs)}
random.shuffle(items); json.dump(items, open('grade_in.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0); json.dump(gmap, open('gmap_SECRET.json', 'w'))
print(len(items), 'items')
