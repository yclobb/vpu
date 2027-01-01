"""Build blind grading packets: per question, key + the 5 readers' answers shuffled as 1/2/3 (order secret in gmap5_SECRET.json)."""
import json, glob, random, os
random.seed(22); out = []; gmap = {}
for f in sorted(glob.glob('key/*.json')):
    k = json.load(open(f)); c = k['clip']
    A = {n: json.load(open(f'ans/{n}_{c}.json'))['answers'] for n in 'KMVNP'}
    for i, q in enumerate(k['questions']):
        o = random.sample('KMVNP', 5); gmap[f'{c}#{i}'] = o
        out.append({'id': f'{c}#{i}', 'q': q['q'], 'key': q['answer'], 'accept': q.get('accept', ''),
                    'answers': {str(j + 1): (A[n][i] if i < len(A[n]) else '') for j, n in enumerate(o)}})
json.dump(out, open('grade5_in.json', 'w'), indent=1); json.dump(gmap, open('gmap5_SECRET.json', 'w')); print(len(out), 'questions')
