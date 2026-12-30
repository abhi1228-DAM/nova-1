"""English task order, with local model veto on each simulated RGB observation."""
import re
import numpy as np
from cell19 import detect,Cell
from vision_gate import classify,png,LABELS

def order_for(text):
    m=re.fullmatch(r'(?:sort|move|place) (?:the )?(red cube|blue cylinder) (?:then|before) (?:the )?(red cube|blue cylinder)',text.strip().lower().rstrip('.'))
    if not m or m[1]==m[2]:
        raise ValueError('Use Move the red cube then the blue cylinder, or reverse the order.')
    return [int(item=='blue cylinder') for item in m.groups()]


def confirm(rgb,judge=classify):
    positions=detect(rgb)
    labels=[]
    for item,channel in enumerate((0,2)):
        x,y=positions[item]
        r,c=round(256-(x-.25)*800),round(256-y*800)
        crop=rgb[r-40:r+40:2,c-40:c+40:2].astype(float)
        if crop.shape!=(40,40,3):
            raise ValueError('Target outside frame')
        mask=(crop[:,:,channel]>70)&(crop[:,:,channel]>1.55*np.max(np.delete(crop,channel,axis=2),axis=2))
        answer=judge(png((mask*255).astype(np.uint8).tobytes()))
        if answer!=item:
            raise ValueError('Outline and requested object disagree')
        labels.append(LABELS[answer])
    return labels


class DirectedCell(Cell):
    def __init__(self,send,order,priority):
        super().__init__(send,order)
        self.priority=priority

    def choose(self,pending,scene):
        return next(i for i in self.priority if i in pending)


def ground(rgb,text):
    """Independently check the first requested colour against the overhead RGB frame."""
    import base64,json,struct,urllib.request,zlib
    from vision_gate import MODEL
    def chunk(tag,data):
        return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))
    raw=b''.join(bytes([0])+row.tobytes() for row in rgb)
    image=(bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',struct.pack('>IIBBBBB',512,512,8,2,0,0,0))
           +chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
    prompt=('Overhead robot camera. Read the instruction: '+text+
            '. What colour is the FIRST requested object? If it is absent, answer missing.')
    data=dict(model=MODEL,prompt=prompt,images=[base64.b64encode(image).decode()],
              stream=False,think=False,options=dict(temperature=0,num_predict=12),
              format={'type':'string','enum':['red','blue','missing']})
    req=urllib.request.Request('http://127.0.0.1:11434/api/generate',json.dumps(data).encode(),
                               {'Content-Type':'application/json'})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=10) as response:
        colour=json.loads(json.load(response)['response'])
    if colour!=('red','blue')[order_for(text)[0]]:
        raise ValueError('Language and camera check disagree')
    return colour
