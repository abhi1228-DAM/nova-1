"""Local depth-image cross-check for one Unreal mission."""
import argparse, base64, fcntl, hashlib, json, re, secrets, struct
import subprocess, time, urllib.request, zlib
from pathlib import Path
import fetch, nova

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "Reports"
MODEL = "qwen3-vl:2b-instruct"
LABELS = ["square","circle","unknown"]
SLOTS = ["left","middle","right","unknown"]

def png(raw):
    if len(raw)!=1600 or not any(raw):
        raise ValueError("Missing depth data")
    def chunk(tag,body):
        return struct.pack(">I",len(body))+tag+body+struct.pack(">I",zlib.crc32(tag+body))
    rows = b"".join((b"\0"+b"".join(bytes([p])*8 for p in raw[i:i+40]))*8 for i in range(0,1600,40))
    return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",320,320,8,0,0,0,0))
            +chunk(b"IDAT",zlib.compress(rows))+chunk(b"IEND",b""))

def classify(image):
    prompt = "Is the outline of the object a square or a circle? Ignore shading."
    data = dict(model=MODEL, prompt=prompt, images=[base64.b64encode(image).decode()],
                stream=False, think=False, options=dict(temperature=0,num_predict=16),
                format={"type":"string","enum":LABELS})
    request = urllib.request.Request("http://127.0.0.1:11434/api/generate",
                                     json.dumps(data).encode(),{"Content-Type":"application/json"})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request,timeout=65) as response:
        answer=json.loads(json.load(response)["response"])
    if answer not in LABELS[:2]:
        raise ValueError("Uncertain prediction")
    return LABELS.index(answer)

def detect(raw):
    if len(raw)!=3840:
        raise ValueError("Partial frame")
    for start in (0,28,56):
        tile=b"".join(raw[j+start:j+start+40] for j in range(0,3840,96))
        outline=classify(png(tile))
        depths=[p for p in tile if p]
        if not 90<=len(depths)<=300:
            raise ValueError("Unexpected silhouette")
        yield 2 if outline==1 and max(depths)-min(depths)>40 else outline

def decide(raw,item):
    ids=list(detect(raw))
    if sorted(ids)!=[0,1,2]:
        raise ValueError("Ambiguous scene")
    return ids.index(item)

def run(items,reverse=False,drop=False):
    import skills
    ids=[items] if type(items)==int else items
    seq=nova.digits(ids)
    log=REPORT/"play.log"
    for i in range(3):
        for ext in ("raw","reply"):
            (REPORT/f"vlm{i}.{ext}").unlink(missing_ok=True)
    if log.exists():
        log.replace(REPORT/"previous.log")
    key=secrets.token_hex(12)
    cmd=["bash","Preview.command","-NovaQueue","-NovaItems="+seq,"-Shuffle",
         "-MovingGate","-NovaVision","-VisionKey="+key]
    if reverse:
        cmd.append("-ReverseSlots")
    if drop:
        cmd.append("-DropFrame")
    start=time.monotonic()
    slots=[]
    with subprocess.Popen(cmd,cwd=ROOT) as proc:
        for i,item in enumerate(ids):
            raw=REPORT/f"vlm{i}.raw"
            reply=REPORT/f"vlm{i}.reply"
            deadline=time.monotonic()+150
            while proc.poll() is None and time.monotonic()<deadline:
                if raw.exists() and raw.stat().st_size==3840:
                    break
                time.sleep(.1)
            if proc.poll() is not None:
                break
            t=time.monotonic()
            result="deny"
            try:
                slot=decide(raw.read_bytes(),item)
                slots.append(slot)
                result=f"{key}-{i}-{item}-{slot}"
                print(MODEL,SLOTS[slot],round(time.monotonic()-t,3),"s for three crops",flush=True)
            except Exception as exc:
                print("Blocked",exc,flush=True)
            tmp=reply.with_suffix(".tmp")
            tmp.write_text(result)
            tmp.replace(reply)
            if result=="deny":
                break
        code=proc.wait()
    events=log.read_text(errors="replace")
    done,status=nova.verify(events,ids,code)
    print(status,done,round(time.monotonic()-start,2),"seconds")
    if status!="complete" or len(slots)!=len(ids):
        return False
    accepted=re.findall(r"LAB20 AGREEMENT slot=([012])",events)
    return list(map(int,accepted))==slots and [a["item"] for a in skills.extract(events)]==ids

if __name__=="__main__":
    import skills
    parser=argparse.ArgumentParser()
    parser.add_argument("request",nargs="+",help="One quoted English command per pickup, or a saved skill name with --skill")
    parser.add_argument("--skill",action="store_true")
    parser.add_argument("--reverse",action="store_true")
    parser.add_argument("--drop",action="store_true")
    args=parser.parse_args()
    REPORT.mkdir(exist_ok=True)
    with (REPORT/"queue.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:
            if args.skill:
                if len(args.request)!=1:
                    parser.error("Use one skill name")
                db=nova.connect(ROOT/"Saved/nova17.sqlite")
                skills.initialise(db)
                ids=[a["item"] for a in skills.load(db,args.request[0])]
            else:
                ids=[fetch.parse(text) for text in args.request]
            nova.digits(ids)
        except ValueError as exc:
            parser.error(str(exc))
        raise SystemExit(0 if run(ids,args.reverse,args.drop) else 1)
