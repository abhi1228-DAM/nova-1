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

def run(item,reverse):
    raw=REPORT/"vlm.raw"
    reply=REPORT/"vlm.reply"
    log=REPORT/"play.log"
    for path in (raw,reply):
        path.unlink(missing_ok=True)
    if log.exists():
        log.replace(REPORT/"previous.log")
    key=secrets.token_hex(12)
    cmd=["bash","Preview.command","-NovaQueue","-NovaItems="+str(item),"-Shuffle",
         "-MovingGate","-NovaVision","-VisionKey="+key]
    if reverse:
        cmd.append("-ReverseSlots")
    with subprocess.Popen(cmd,cwd=ROOT) as proc:
        deadline=time.monotonic()+100
        while proc.poll() is None and time.monotonic()<deadline:
            if raw.exists() and raw.stat().st_size==3840:
                break
            time.sleep(.1)
        start=time.monotonic()
        result="deny"
        try:
            frame=raw.read_bytes()
            slot=decide(frame,item)
            result=f"{key}-{item}-{slot}"
            print(MODEL,SLOTS[slot],round(time.monotonic()-start,3),"s for three crops",flush=True)
        except Exception as exc:
            print("Blocked",exc,flush=True)
        tmp=reply.with_suffix(".tmp")
        tmp.write_text(result)
        tmp.replace(reply)
        code=proc.wait()
    events=log.read_text(errors="replace")
    done,status=nova.verify(events,[item],code)
    print(status)
    return (result!="deny" and status=="complete" and f"LAB20 AGREEMENT slot={slot}" in events
            and f"LAB16 DELIVER id={item} " in events)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("request")
    parser.add_argument("--reverse",action="store_true")
    args=parser.parse_args()
    try:
        item=fetch.parse(args.request)
    except ValueError as exc:
        parser.error(str(exc))
    REPORT.mkdir(exist_ok=True)
    with (REPORT/"queue.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        raise SystemExit(0 if run(item,args.reverse) else 1)
