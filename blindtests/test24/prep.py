"""test24: VPU6 (safe ideas) at 3000 and 1500 tokens, on the test22+23 questions. Dev check: these clips were studied while building VPU6.
Neutral names: clips c01-c23, packs X / Y. Mapping in SECRET.json (readers and grader never see it)."""
import json, os, random, shutil
V6 = 'C:/Users/liu98/Documents/vpu/v6'; BT = 'C:/Users/liu98/Documents/vpu-public/blind_tests'; HERE = os.path.dirname(os.path.abspath(__file__))
names = [f'22-{i:02d}' for i in range(1, 16)] + [f'23-{i:02d}' for i in range(1, 9)]
random.seed(24); order = names[:]; random.shuffle(order)
conds = {'X': 'packs_v2', 'Y': 'packs_1500'}
secret = {'clips': {f'c{i+1:02d}': n for i, n in enumerate(order)}, 'packs': {'X': 'VPU6 3000', 'Y': 'VPU6 1500'}}
os.makedirs(f'{HERE}/q', exist_ok=True); os.makedirs(f'{HERE}/ans', exist_ok=True)
for c, n in secret['clips'].items():
    t, k = n.split('-'); qs = json.load(open(f'{BT}/test{t}/c{k}.json', encoding='utf-8'))
    json.dump({'clip': c, 'questions': [{'q': q['question']} for q in qs]}, open(f'{HERE}/q/{c}.json', 'w', encoding='utf-8'), ensure_ascii=False)
    for X, src in conds.items():
        d = f'{HERE}/packs/{X}/{c}'; shutil.rmtree(d, ignore_errors=True); shutil.copytree(f'{V6}/{src}/{n}', d)
json.dump(secret, open(f'{HERE}/SECRET.json', 'w'), indent=1)
print({X: len(os.listdir(f'{HERE}/packs/{X}')) for X in conds}, 'question files', len(os.listdir(f'{HERE}/q')))
