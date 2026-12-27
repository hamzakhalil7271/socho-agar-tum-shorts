"""writer.py [want] : adds new episodes to episodes/ (Google Gemini free tier, key in GEMINI_API_KEY)"""
import glob,json,os,re,sys,time,urllib.request
from pack import check,FX
from winner import hint,title_problem
CHANNEL='UCpblaSMysaE3LR4PwWhhDaw'
KEY=os.environ.get('GEMINI_API_KEY','').strip(); API='https://generativelanguage.googleapis.com/v1beta/'; UA={'User-Agent':'video-writer/1.0'}
def http(u,body=None,h={}):
    r=urllib.request.Request(u,json.dumps(body).encode() if body else None,{**UA,**h,'Content-Type':'application/json'})
    with urllib.request.urlopen(r,timeout=180) as f: return json.load(f)
def models():
    M=[m['name'] for m in http(API+'models?pageSize=200',h={'x-goog-api-key':KEY})['models'] if 'generateContent' in m.get('supportedGenerationMethods',[])]
    v=lambda n:[float(x) for x in re.findall(r'gemini-(\d+(?:\.\d+)?)',n)]; f=[m for m in M if re.fullmatch(r'models/gemini-[\d.]+-flash(-lite)?',m)]
    f.sort(key=lambda n:-v(n)[0]); return [m for m in f if 'lite' not in m][:5]+[m for m in f if 'lite' in m][:2]
MODELS=[]
def ask(prompt,temp=.7):
    global MODELS
    MODELS=MODELS or models(); last=None
    for k in range(3):
        for m in list(MODELS):
            try:
                j=http(API+m+':generateContent',dict(contents=[dict(role='user',parts=[dict(text=prompt)])],generationConfig=dict(temperature=temp,responseMimeType='application/json')),{'x-goog-api-key':KEY})
                t=''.join(p.get('text','') for p in j['candidates'][0]['content']['parts'] if not p.get('thought')); return json.loads(re.sub(r'^```(json)?|```$','',t.strip()),strict=False)
            except Exception as e:
                c=getattr(e,'code',None); b=e.read().decode('utf-8','replace') if c else ''; q=sorted(set(re.findall(r'"quotaId":\s*"([^"]+)"',b)))
                last=f'{m} {type(e).__name__} {c or ""} {" ".join(q)}'; print('model retry',last)
                if m in MODELS: MODELS.remove(m)          # gone (404) or out of quota for today: drop it; busy or slow: try it last
                if c!=404 and not any('PerDay' in x for x in q): MODELS.append(m)
                time.sleep(6)
        if not MODELS: break
        time.sleep(45)
    raise SystemExit('Gemini not answering: '+str(last))

def main():
    hint(CHANNEL)
    want=int(sys.argv[1]) if len(sys.argv)>1 else 1
    if not KEY: print('::warning::no GEMINI_API_KEY, writer skipped'); return
    F=sorted(glob.glob('episodes/*.json')); old=[json.load(open(f,encoding='utf-8')) for f in F]; ex=json.dumps({k:v for k,v in old[len(old)%6].items() if k!='id'},ensure_ascii=False); made=0
    ideas=ask(f'''You plan a viral Urdu "what if ... happened for a year" short film channel for Pakistan. Each video follows ONE big change of the everyday world step by step through time (day 1, week 2, month 6 ...).
Already made, never repeat the same change or a close cousin: {json.dumps([o['title'] for o in old])}
Never: religion, politics, war, crime, real people, disease outbreaks, medicine, suicide.
Give 6 very different ideas (nature, city life, body, animals, technology, sky, sea, food). Each must be easy to understand in one sentence, hit daily life of ordinary people, and show very different pictures.{hint(CHANNEL)}JSON list of {{"idea":"English sentence","slug":"two-words-roman-urdu","shape":"which twist or ending makes this one different from the others"}}.''',1.0)
    for it in ideas:
        if made>=want: break
        print('IDEA',it.get('idea')); errs=''
        try:
            for tr in range(4):
                E=ask(f'''Write one episode about: {it['idea']} Twist: {it['shape']}
Simple spoken Pakistani Urdu, short strong sentences like a film narrator, Urdu script, numbers as Urdu words, no English letters. 16-19 scenes, 8-15 words per scene, 190-240 words in total.
Scene 1 = shocking hook question. Then the change grows step by step, every scene a NEW concrete consequence that surprises (never general talk). Around two thirds in people adapt, then a turn that nobody expected, one quiet strong thought, and the last scene is a question to the viewer.
{hint(CHANNEL)}Consequences must be scientifically sensible. No invented statistics, no "scientists say". No claims about health, weight or medicine. Time labels always with digits.
"when": time label in Roman Urdu like "Din 1", "Hafta 2", "Mahina 6", "1 Saal", only on the scene where a new stage starts, 6-8 different labels, else "". Choose the time steps that fit this idea. Scene 1 has "".
"prompt": English description of ONE clear photorealistic picture that shows exactly what the sentence says: subject, action, place, light. Pakistani people and places where it fits. No text, signs, screens with words, blood, dead people, flags, religious buildings or weapons. Every scene another place and camera distance.
"fx": 0-3 of {json.dumps(sorted(FX))}; use "boom" on every scene with a time label.
"title": Roman Urdu, starts with Agar, a question, max 75 characters, one emoji. "caption": one Roman Urdu sentence and one question. "hashtags": 5, first two "#sochoagartum","#whatif".
Example of the format and quality (never copy its sentences): {ex}
{errs}
Return one JSON object with title, caption, hashtags, scenes.''',.8)
                r=check(E)
                r=list(r or [])+([title_problem(E.get('title') or '')] if title_problem(E.get('title') or '') else [])
                if r: errs='Your last try: '+json.dumps(E,ensure_ascii=False)+' Keep what is good, fix these problems: '+'; '.join(r); print(tr,r); continue
                V=ask(f'''You are a strict Urdu editor and science checker for a short "what if" film. Correct the script yourself: for every sentence that is scientifically false, unnatural Urdu, or does not match its picture, give a corrected version of the same length and tone (Urdu script, no digits, no English letters). Leave good sentences alone.
JSON {{"hook":1-10,"urdu":1-10,"surprise":1-10,"broken":true only if the whole idea makes no sense,"fixes":[{{"scene":1,"ur":"corrected sentence","prompt":"corrected picture, or empty if the picture is fine","why":"short"}}]}}
SCRIPT: {json.dumps({"title":E["title"],"scenes":[{"scene":i+1,**x} for i,x in enumerate(E["scenes"])]},ensure_ascii=False)}''',0)
                fx=V.get('fixes') or []; print('score',V['hook'],V['urdu'],V['surprise'],'fixes',len(fx))
                if V.get('broken') or min(V['hook'],V['urdu'],V['surprise'])<7 or len(fx)>8: errs=f"Your last try was scored {json.dumps(V,ensure_ascii=False)}. Write a better one."; continue
                for x in fx:
                    q=E['scenes'][int(x['scene'])-1]
                    if x.get('ur'): q['ur']=x['ur']
                    if len(x.get('prompt') or '')>=40: q['prompt']=x['prompt']
                r=check(E)
                if r: errs='Fix these problems of your last try: '+'; '.join(r); print(tr,errs); continue
                n=1+max(int(os.path.basename(f)[:3]) for f in glob.glob('episodes/*.json')); E={'id':f"{n:03d}-"+re.sub('[^a-z0-9]+','-',it['slug'].lower()).strip('-')[:30],**{k:E[k] for k in('title','caption','hashtags','scenes')},'by':'gemini'}
                json.dump(E,open(f"episodes/{E['id']}.json",'w',encoding='utf-8'),ensure_ascii=False,indent=0); made+=1; print('NEW',E['id'],E['title']); break
        except (KeyError,TypeError,AttributeError,ValueError,OSError) as x: print('idea failed',repr(x))
    print('written',made)
if __name__=='__main__': main()
