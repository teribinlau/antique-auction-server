import sys, numpy as np
from PIL import Image
def pixelize(src, W, H, colors, out=None):
    """median-ish sample each cell, then one shared palette, no dithering"""
    im=Image.open(src).convert('RGB') if isinstance(src,str) else src
    k=4
    a=np.asarray(im.resize((W*k,H*k),Image.BOX)).reshape(H,k,W,k,3).transpose(0,2,1,3,4)[:,:,1:3,1:3].reshape(H,W,4,3)
    m=np.median(a,axis=2).astype('uint8')
    p=Image.fromarray(m).quantize(colors,method=Image.MEDIANCUT,kmeans=4,dither=Image.Dither.NONE).convert('RGB')
    if out: p.save(out)
    return p
if __name__=='__main__':
    for W,H,c in ((640,360,48),(844,476,64)):
        p=pixelize('scene_v1.jpg',W,H,c)
        x0,x1,y0,y1=[int(v) for v in (W*.17,W*.62,H*.27,H*.72)]
        z=1200//(x1-x0)
        p.crop((x0,y0,x1,y1)).resize(((x1-x0)*z,(y1-y0)*z),0).save(f'g{W}.png')
