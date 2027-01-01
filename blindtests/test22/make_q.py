"""Reader question files: the key's questions with ONLY the "q" field (no answer, accept, evidence, type)."""
import json, glob, os
for f in sorted(glob.glob('key/*.json')):
    k = json.load(open(f)); json.dump({'clip': k['clip'], 'questions': [{'q': q['q']} for q in k['questions']]}, open('q/' + os.path.basename(f), 'w'), indent=1)
print(len(glob.glob('q/*.json')), 'question files')
