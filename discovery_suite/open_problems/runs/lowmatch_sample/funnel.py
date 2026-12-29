"""Pass 1 (local): filter the streamed concatenation of pairs/part-*.csv.gz (gzip members) from stdin."""
import csv, gzip, json, collections, sys, io
COLS="score,problem_key,problem_cat,problem_type,theorem_key,theorem_cat,cross_category,problem_snippet,theorem_snippet,match,problem_year,theorem_year,theorem_type,theorem_has_proof,problem_external,problem_cats,theorem_cats".split(",")
def arx(k):
    i=k.split("::")[0].split("/")[-1]
    try: y=int(i[:2]); return (y+(1900 if y>90 else 2000))*100+int(i[2:4])
    except Exception: return 0
F=collections.Counter(); w=csv.writer(gzip.open("cand.csv.gz","wt",newline="",compresslevel=3)); w.writerow(COLS)
for row in csv.reader(io.TextIOWrapper(gzip.GzipFile(fileobj=sys.stdin.buffer),newline="")):
    if row[0]=="score" or len(row)<len(COLS): continue
    r=dict(zip(COLS,row)); m=float(r["match"]); F["all"]+=1
    if F["all"]%2000000==0: print(dict(F),flush=True)
    if m<0.3: continue
    F["match>=0.3"]+=1
    if len(r["problem_snippet"].split())<20: continue
    F["+problem>=20w"]+=1
    if r["theorem_has_proof"]!="1": continue
    F["+proof"]+=1
    if arx(r["theorem_key"])<arx(r["problem_key"]): continue
    F["+theorem not older"]+=1
    if r["theorem_type"]=="lemma": continue
    F["+not lemma"]+=1
    if float(r["score"])<25: continue
    F["+bm25>=25"]+=1
    if m>=0.8: F["of which match>=0.8 (judged)"]+=1; continue
    F["candidates (0.3<=match<0.8)"]+=1; w.writerow(row[:len(COLS)])
json.dump(F,open("funnel.json","w")); print("FUNNEL",json.dumps(F)); print("DONE")
