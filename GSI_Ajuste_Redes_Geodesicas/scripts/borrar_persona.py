import cv2, numpy as np, random
from PIL import Image
def fill(im, m, pick, B=30, S=18, seed=1):
    random.seed(seed); H,W=im.shape[:2]; out=im.copy().astype(np.float32)
    w=np.ones((B,B),np.float32); r=np.minimum(np.arange(B),np.arange(B)[::-1])+1; w=np.minimum.outer(r,r).astype(np.float32); w=np.minimum(w/6,1)[...,None]
    ys,xs=np.where(m>0)
    for y in range(max(0,ys.min()-B//2),min(H-B,ys.max()),S):
        for x in range(max(0,xs.min()-B//2),min(W-B,xs.max()),S):
            if m[y:y+B,x:x+B].max()==0: continue
            for _ in range(800):
                sx,sy=pick(x,y)
                if 0<=sx<W-B and 0<=sy<H-B and m[sy:sy+B,sx:sx+B].max()==0: break
            out[y:y+B,x:x+B]=out[y:y+B,x:x+B]*(1-w)+im[sy:sy+B,sx:sx+B]*w
    mm=cv2.GaussianBlur(m,(9,9),0)[...,None]/255.0
    return (out*mm+im*(1-mm)).clip(0,255).astype(np.uint8)
def load(p): return cv2.cvtColor(np.array(Image.open(p).convert("RGB")),cv2.COLOR_RGB2BGR)
