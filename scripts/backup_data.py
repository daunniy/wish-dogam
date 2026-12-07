"""데이터 백업: data/ 의 원본 json·js 를 gz 로 묶어 data/backup/<이름>/ 에 저장하고, 상품 수·해시를 MANIFEST.json 에 기록.
   사용: python scripts/backup_data.py <이름>   (예: pre-dedup-20261207)
   복원: gunzip -c data/backup/<이름>/added.json.gz > data/added.json  (파일별)"""
import gzip,hashlib,json,os,sys,time
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=os.path.join(ROOT,"data")
SKIP={"bundle.js"}
def main(name):
    out=os.path.join(D,"backup",name);os.makedirs(out,exist_ok=True)
    man={"name":name,"files":{}, "counts":{}}
    for f in sorted(os.listdir(D)):
        p=os.path.join(D,f)
        if not os.path.isfile(p) or f in SKIP or not f.endswith((".json",".js")):continue
        raw=open(p,"rb").read()
        with gzip.open(os.path.join(out,f+".gz"),"wb",9) as g:g.write(raw)
        man["files"][f]={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
    def n(f,key=None):
        try:
            o=json.load(open(os.path.join(D,f),encoding="utf-8"));return len(o[key] if key else o)
        except Exception:return None
    man["counts"]={"catalog.items":n("catalog.json","items"),"added":n("added.json"),"extra":n("extra.json"),"hidden":n("hidden.json"),"dup":n("dup.json"),"market":n("market.json")}
    json.dump(man,open(os.path.join(out,"MANIFEST.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    print(name,man["counts"])
if __name__=="__main__":main(sys.argv[1] if len(sys.argv)>1 else "backup-"+time.strftime("%Y%m%d"))
