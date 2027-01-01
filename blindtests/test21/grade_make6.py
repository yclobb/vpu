"""Build blind grading packets: per question, key + the 6 readers' answers shuffled as 1/2/3 (order secret in gmap6_SECRET.json)."""
import json, glob, random, os
random.seed(13); out = []; gmap = {}
for f in sorted(glob.glob('key/*.json')):
    k = json.load(open(f)); c = k['clip']
    A = {n: json.load(open(f'ans/{n}_{c}.json'))['answers'] for n in 'KMRTEV'}
    for i, q in enumerate(k['questions']):
        o = random.sample('KMRTEV', 6); gmap[f'{c}#{i}'] = o
        out.append({'id': f'{c}#{i}', 'q': q['q'], 'key': q['answer'], 'accept': q.get('accept', ''),
                    'answers': {str(j + 1): (A[n][i] if i < len(A[n]) else '') for j, n in enumerate(o)}})
json.dump(out, open('grade6_in.json', 'w'), indent=1); json.dump(gmap, open('gmap6_SECRET.json', 'w')); print(len(out), 'questions')
