"""Fixed screen-space arc and crest transition. Video buffers are BGR uint8."""
from pathlib import Path
from functools import lru_cache
import cv2 as cv
import numpy as np
from timeline import smooth

PEARL = np.array([244, 252, 255], np.float32)
GOLD = np.array([85, 186, 255], np.float32)
R = .18326

def read_mask(path):
    im = cv.imdecode(np.fromfile(str(path), dtype=np.uint8), cv.IMREAD_UNCHANGED)
    if im is None or im.dtype != np.uint8:
        raise ValueError(f"{Path(path).name} 需要 8 位透明 PNG 或黑底白形灰度 PNG")
    if im.ndim == 3 and im.shape[-1] == 4:
        im = im[:, :, 3]
    elif im.ndim != 2:
        raise ValueError(f"{Path(path).name} 缺透明通道，请用透明 PNG 或灰度蒙版")
    if im.max() < 128 or im.min() >= 128:
        raise ValueError(f"{Path(path).name} 的轮廓为空或底色不透明")
    return im

def mix(a, b, t):
    return cv.addWeighted(a, 1.-t, b, t, 0.)

def paint(region, alpha, color=PEARL):
    alpha = alpha[:, :, None]
    region[:] = np.clip(region*(1-alpha)+color*alpha, 0, 255)

def field(mask):
    binary = (mask >= 128).astype("uint8")
    return (cv.distanceTransform(binary, cv.DIST_L2, 5)
            - cv.distanceTransform(1-binary, cv.DIST_L2, 5))

class Finish:
    def __init__(self, width, masks):
        self.w, self.h = w, h = width, width*9//16
        # Work only on a small square that encloses the ring. Pixel centers are at i+.5.
        m = int(.23*h)+2
        self.box = np.s_[h//2-m:h//2+m, w//2-m:w//2+m]
        xy = (np.arange(2*m, dtype=np.float32)+.5-m)/h
        self.x, self.y = xy[None,:], xy[:,None]
        self.d = abs(np.hypot(self.x, self.y)-R)
        self.ang = np.arctan2(self.x, -self.y) % (2*np.pi)
        self.masks = masks
        self.seal_size = round((R/.2715)*h/2)*2
        self.big = np.s_[(h-self.seal_size)//2:(h+self.seal_size)//2,
                         (w-self.seal_size)//2:(w+self.seal_size)//2]
        self.core_field = None
        if "core" in masks:
            self.core_field = field(self.art("core", self.seal_size))

    @lru_cache(maxsize=10)
    def art(self, name, width):
        src = self.masks[name]
        h = max(1, round(width*src.shape[0]/src.shape[1]))
        return cv.resize(src, (width,h), interpolation=cv.INTER_AREA if width<src.shape[1] else cv.INTER_CUBIC)

    def ring(self, im, k):
        if k <= 13 or k >= 728:
            return
        alpha = smooth(k, 13.5, 25.5)*(1-smooth(k, 711, 728))
        tip = 2*np.pi*min(1., (k/30-.45)/21.36)
        roi = im[self.box]
        target = roi.astype(np.float32)
        d = self.d if k >= 655 else np.where(self.ang <= tip, self.d, 1.)
        thick = .00235-.00032*smooth(k,654,680)+.0016*smooth(k,697,717)
        # The warm light moves, never the center or radius.
        if k < 670:
            x = self.x - R*np.sin(tip)
            y = self.y + R*np.cos(tip)
            e2 = (x*x+y*y).astype(np.float32)
            d = np.minimum(d, np.sqrt(e2))
            spot = (.43*np.exp(-e2/.011**2)+.18*np.exp(-e2/.032**2))
            target += (spot*alpha*(1-smooth(k,654,670)))[:,:,None]*GOLD
        shadow = .49*np.exp(-(d/.0052)**2)
        target *= (1-alpha*shadow)[:,:,None]
        weight = np.clip((thick-d)*self.h/1.4+.5, 0, 1)
        paint(target, weight*alpha)
        roi[:] = target.clip(0,255).astype("uint8")

    def stamp(self, im, key, x, y, width, opacity, sweep=0):
        if key not in self.masks or opacity <= 0:
            return
        w = round(width*self.h)
        mask = self.art(key, w)
        h = mask.shape[0]
        left = round(self.w*.5+x*self.h-w*.5)
        top = round(self.h*.5+y*self.h-h*.5)
        if top < 1 or left < 0 or top+h+2 > self.h or left+w > self.w:
            raise ValueError(key+" 超出画面，请检查画布比例或去掉多余的透明边")
        a = mask.astype(np.float32)/255
        if sweep:
            a *= np.clip(opacity*(1+sweep)-sweep*np.linspace(0,1,w),0,1)[None,:]
        else:
            a *= opacity
        shade = im[top+2:top+2+h, left:left+w]
        paint(shade, a*.27, 0.)
        paint(im[top:top+h, left:left+w], a)

    def sign(self, im, k, use_matte):
        focus = 1-smooth(k, 738, 754)
        if k < 754:
            if not use_matte and "core" in self.masks:
                paint(im[self.big], self.art("core",self.seal_size).astype(np.float32)
                      * (smooth(k,701,710)*focus/255))
            a = self.art("seal",self.seal_size).astype(np.float32)/255
            if use_matte:
                inner = self.art("core",self.seal_size).astype(np.float32)/255
                a = np.maximum(a*smooth(k,706,730), inner*smooth(k,709,710))
            else:
                a *= smooth(k,706,730)
            paint(im[self.big], a*focus)
        if k < 735:
            return
        # Independent lockup in headroom. Keep the lower gate unobstructed.
        size = .164
        sx = -.2205 if "name" in self.masks else 0.
        band = round(.42*self.h)
        v = np.linspace(0.,1.,band,dtype=np.float32)
        opacity = .45*smooth(k,735,757)*(1.-.4*smooth(k,882,946))
        im[:band] = (im[:band]*(1-opacity*(1-v*v*(3-2*v)))[:,None,None]).astype("uint8")
        self.stamp(im, "seal", sx, -.341, size, smooth(k,752,765))
        self.stamp(im, "name", .096, -.343, 2.512*size, smooth(k,751,774), .65)
        self.stamp(im, "motto", 0, -.194, 1.533*size, smooth(k,850,896), .68)

    def frame(self, shots, k):
        # At most two adjacent landscapes overlap. Do not bake the ring into the footage.
        if k < 648:
            im = next(iter(shots.values())).copy()
            self.ring(im, k)
        else:
            landscape = shots.get("day")
            for label, a, b in (("lake",765,787), ("gate",817,831), ("night",897,917)):
                if label in shots:
                    scene = shots[label]
                    landscape = scene if landscape is None else mix(landscape, scene, smooth(k,a,b))
            masked = "matte" in shots and self.core_field is not None
            if k < 711:
                hero = shots["hero"]
                if k < 657:
                    im = mix(shots["orb_b"], hero, smooth(k,648,656))
                elif k < 688:
                    im = hero.copy()
                else:
                    im = mix(hero, landscape, smooth(k,688 if masked else 698,709))
                self.ring(im,k)
                if masked:
                    matte = shots["matte"]
                    if k < 701:
                        paint(im, matte.astype(np.float32)*(smooth(k,648,656)/255), hero)
                    else:
                        t = smooth(k,701,710)
                        cur = field(matte[self.big])
                        sdf = cv.addWeighted(cur,1.-t,self.core_field,t,0.)
                        sigma = .25+.0044*self.h*np.sin(t*np.pi)
                        sdf = cv.GaussianBlur(sdf,(0,0),sigma)
                        a = np.clip(.5+.6*sdf,0.,1.)
                        color = hero[self.big]*(1.-t)+PEARL*t
                        paint(im[self.big], a, color)
            else:
                im = landscape.copy()
                self.ring(im,k)
            self.sign(im,k,"matte" in self.masks and self.core_field is not None)
        if k < 21 or k >= 989:
            gain = smooth(k,0,20.7)*(1-smooth(k,989,1018))
            im = cv.convertScaleAbs(im,alpha=gain)
        return im
