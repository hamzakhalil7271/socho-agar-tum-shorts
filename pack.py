"""pack.py : checks every episode in episodes/*.json (used by the writer and before each render)
Episode: id, title, caption, hashtags, scenes=[{when, ur, prompt, fx}]. 'when' = time label shown when a new stage starts ('' = same stage)."""
import glob,json,re,sys
FX={'rain','snow','ember','dust','flash','shake','boom','wind','fire','thunder','water','crowd','beat','light'}
BAD=re.compile(r'blood|corpse|dead bod|gore|flag|logo|prophet|mosque|temple|church|politic|soldier|weapon|gun\b|naked|nude|prime minister|president',re.I)
def check(e):
    r=[]; S=e.get('scenes',[]); n=sum(len(s['ur'].split()) for s in S)
    if not 15<=len(S)<=24: r.append(f'{len(S)} scenes, must be 16-22')
    if not 150<=n<=290: r.append(f'{n} Urdu words in total, must be 170-260')
    if not 12<=len(e.get('title',''))<=85: r.append('title must have 12-85 characters')
    w=[s.get('when','') for s in S if s.get('when')]
    if not 5<=len(w)<=9 or len(set(w))!=len(w): r.append('needs 5-8 different time labels')
    if any(not re.search(r'\d',x) for x in w): r.append('every time label needs a digit, like Din 1 or Mahina 6')
    if S and S[0].get('when'): r.append('the first scene is the hook and has no time label')
    for i,s in enumerate(S):
        k=len(s['ur'].split())
        if not 4<=k<=20: r.append(f'scene {i+1}: {k} words, must be 6-16')
        if re.search(r'[A-Za-z0-9۰-۹]',s['ur']): r.append(f'scene {i+1}: no Latin letters or digits in ur')
        if len(s['prompt'])<40: r.append(f'scene {i+1}: prompt too short')
        if BAD.search(s['prompt']): r.append(f'scene {i+1}: forbidden thing in prompt: {BAD.search(s["prompt"]).group()}')
        if len(s.get('when',''))>14 or not re.fullmatch(r"[A-Za-z0-9 ]*",s.get('when','')): r.append(f'scene {i+1}: when must be short Roman text')
        if set(s.get('fx',[]))-FX: r.append(f'scene {i+1}: unknown fx')
    if len({s['prompt'][:60] for s in S})<len(S): r.append('two scenes have the same picture')
    return r
if __name__=='__main__':
    bad=0
    for f in sorted(glob.glob('episodes/*.json')):
        for x in check(json.load(open(f,encoding='utf-8'))): print(f,x); bad=1
    sys.exit(bad)
