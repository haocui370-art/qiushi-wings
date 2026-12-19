"""Read by presentation timestamp. No network paths, stock footage or implicit loops."""
import contextlib
import json
import math
import subprocess
import wave
from pathlib import Path
import av
import cv2 as cv
import imageio_ffmpeg
import numpy as np
from timeline import FRAMES, FPS, RATE, SEQUENCE, MAIN, ROLES, span, framing, num
from composite import read_mask

cv.setNumThreads(2)

def local(base, name):
    if not isinstance(name, str) or not name or "://" in name:
        raise ValueError("请填写本地文件路径")
    p = (base / name).resolve()
    if not p.is_file():
        raise ValueError(f"找不到 {name}")
    return p

def book_generator(width):
    try:
        import moderngl as gl
        from book import Book
        try:
            ctx = gl.create_standalone_context(require=330)
        except Exception:
            ctx = gl.create_standalone_context(require=330, backend="egl")
        return Book(ctx, (width, width*9//16))
    except Exception as exc:
        raise ValueError("三维翻书需要 ModernGL 与 OpenGL 3.3，也可将 @book 改为实拍路径。"+str(exc)) from exc

def probe(p):
    with av.open(str(p)) as c:
        if not c.streams.video:
            raise ValueError(f"{p.name} 没有画面")
        s = c.streams.video[0]
        dur = float(s.duration*s.time_base) if s.duration else (c.duration or 0)/1e6
        if not dur or not s.average_rate:
            raise ValueError(f"{p.name} 缺少时长或帧率，请转为恒定帧率视频")
        return s.width, s.height, dur, float(s.average_rate)

def inspect_project(path, width):
    cfg = json.loads(path.read_text(encoding="utf-8-sig"))
    base = path.parent
    errors, warnings, files, masks = [], [], {}, {}
    if not isinstance(cfg, dict) or any(not isinstance(cfg.get(k),dict) for k in ("shots","audio","identity")):
        raise ValueError("工程需要 shots、identity、audio 三个对象，请从模板开始")
    shots = cfg["shots"]
    for key in MAIN:
        try:
            item = shots.get(key)
            if not isinstance(item,dict):
                raise ValueError("缺少镜头配置")
            spans = []
            for seg in SEQUENCE:
                if seg[0] != key:
                    continue
                spans.append(span(item,seg))
                framing(item,seg,seg[1])
            if key=="book" and item.get("file")=="@book":
                files[key] = book_generator(width)
                continue
            p = local(base, item.get("file"))
            w,h,dur,fps = probe(p)
            need = max(t for _,t in spans)
            if dur+.0001 < need:
                raise ValueError(f"{p.name} 需覆盖至 {need:.3f}s，实际 {dur:.3f}s")
            max_zoom = max(framing(item, (key,*MAIN[key],None), i)[2] for i in (MAIN[key][0],MAIN[key][1]-1))
            if max(width/w, (width*9//16)/h)*max_zoom > 1.05:
                warnings.append(f"{key} 裁后需要放大，请核对清晰度")
            if key == "hero" and "matte" in item and item["matte"]:
                mask = local(base,item["matte"])
                mw,mh,mdur,mfps = probe(mask)
                if (w,h)!=(mw,mh) or abs(fps-mfps)>.001 or mdur+.0001 < need:
                    raise ValueError("蒙版视频应与 hero 同宽高、帧率且覆盖动作")
                files["matte"]=mask
                masks["matte"]=True
            files[key]=p
        except Exception as exc:
            errors.append(f"{key}（{ROLES[key]}） {exc}")
    for k in ("seal","core","name","motto"):
        v = cfg["identity"].get(k)
        if not v and k != "seal":
            continue
        try:
            mask=read_mask(local(base,v))
            h,w=mask.shape
            if k in ("core","seal") and w!=h:
                raise ValueError("请在正方形画布上保持原比例，四周补透明边")
            if k=="name" and w/h<1.5 or k=="motto" and w/h<1:
                raise ValueError("请使用横排字标")
            masks[k]=mask
        except Exception as exc:
            errors.append(f"{k} {exc}")
    if "matte" in files and "core" not in masks:
        errors.append("hero.matte 需配合与校徽同画布对齐的 identity.core")
    if "matte" not in files:
        warnings.append("未给压轴蒙版，使用同位置叠化。精确轮廓过渡需 core 与 matte")
    if "name" not in masks:
        warnings.append("未给校名字标，片尾仅保留已提供的标识")
    try:
        a = cfg["audio"]
        files["audio"] = local(base,a.get("file"))
        start = num(a.get("start",0),"audio.start")
        rate = num(a.get("speed",1),"audio.speed",.5,2)
        pitch = num(a.get("pitch_ratio",1),"audio.pitch_ratio",.5,2)
        num(rate/pitch, "audio.speed / pitch_ratio", .5,2)
        num(a.get("gain_db", -1),"audio.gain_db",-60,12)
        with av.open(str(files["audio"])) as c:
            if not c.streams.audio:
                raise ValueError("没有音轨")
            st=c.streams.audio[0]
            dur=float(st.duration*st.time_base) if st.duration else (c.duration or 0)/1e6
            if dur and dur+.0001 < start+34*rate:
                raise ValueError(f"连续音源需覆盖至 {start+34*rate:.4f}s，实际 {dur:.4f}s")
            if dur and dur < start+34*rate+.25 and (rate!=1 or pitch!=1):
                warnings.append("变速尾端余量不足 0.25 秒，注意检查实际样本数")
    except Exception as exc:
        errors.append(f"audio {exc}")
    for msg in warnings:
        print("提示",msg)
    if errors:
        raise ValueError("请补齐素材或修正配置\n  "+"\n  ".join(errors))
    return cfg, files, masks

def plate(frame, width, box, gray):
    # Decode once per output frame. Fit by a uniform scale and clamp the crop to the sensor.
    height = width*9//16
    x,y,zoom=box
    w,h=frame.width,frame.height
    scale=max(width/w,height/h)*zoom
    dx,dy=width/(2*scale),height/(2*scale)
    cx,cy=min(w-dx,max(dx,x*w)),min(h-dy,max(dy,y*h))
    fmt="gray" if gray else "bgr24"
    if abs(w/h-16/9)<1e-6 and zoom==1.:
        return frame.reformat(width,height,format=fmt,interpolation="BICUBIC").to_ndarray()
    src=frame.to_ndarray(format=fmt)
    transform=np.array([[scale,0,(width-1)*.5-(cx-.5)*scale],
                        [0,scale,(height-1)*.5-(cy-.5)*scale]],np.float64)
    return cv.warpAffine(src,transform,(width,height),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)

def segment_frames(p,item,seg,width,gray=False):
    key,first,stop,pos=seg
    start,end=span(item,seg)
    if not isinstance(p,Path):
        for k in range(first,stop):
            t=start+(k-first)*(end-start)/(stop-first)
            p.draw(t)
            rgb=np.frombuffer(p.out.read(components=3,alignment=1),np.uint8).reshape(width*9//16,width,3)
            yield cv.cvtColor(rgb,cv.COLOR_RGB2BGR)
        return
    with av.open(str(p)) as c:
        st=c.streams.video[0]
        st.thread_count=2
        zero=st.start_time or 0
        if start>.20:
            c.seek(zero+int(max(0,start-.15)/st.time_base),stream=st,backward=True)
        frames=iter(c.decode(st))
        prev=nxt=next(frames,None)
        if prev is None:
            raise ValueError(f"{key} 无法在 {start:.3f}s 解码")
        def ts(f):
            return float((f.pts-zero)*st.time_base)
        for k in range(first,stop):
            t=start+(k-first)*(end-start)/(stop-first)
            while nxt is not None and ts(nxt)<t-1e-7:
                prev,nxt=nxt,next(frames,None)
            cur=prev if nxt is None or abs(ts(prev)-t)<abs(ts(nxt)-t) else nxt
            if abs(ts(cur)-t)>max(.10,1.51/float(st.average_rate)):
                raise ValueError(f"{key} 在 {t:.3f}s 缺帧，请核对变帧率或素材长度")
            yield plate(cur,width,framing(item,seg,k),gray)

def stream(cfg,files,finish):
    active={}
    try:
        for k in range(FRAMES):
            for seg in SEQUENCE:
                key,a,b,pos=seg
                if k==b:
                    active.pop(key).close()
                    if key=="hero" and "matte" in active:
                        active.pop("matte").close()
                if k==a:
                    item=cfg["shots"][key]
                    active[key]=segment_frames(files[key],item,seg,finish.w)
                    if key=="hero" and "matte" in files:
                        active["matte"]=segment_frames(files["matte"],item,seg,finish.w,True)
            yield finish.frame({key:next(g) for key,g in active.items()},k)
    finally:
        for g in active.values():
            g.close()

def audio_master(file,a,dest):
    # A single continuous stereo take. Give the tempo filter a handle before cutting.
    start=a.get("start",0)
    speed=a.get("speed",1.)
    pitch=a.get("pitch_ratio",1.)
    pre=min(start,.6)
    filt=["aresample=44100"]
    if pitch!=1:
        filt += [f"asetrate={round(RATE*pitch)}","aresample=44100"]
    if abs(speed-pitch)>1e-9:
        filt += [f"atempo={speed/pitch:.12f}"]
    args=[imageio_ffmpeg.get_ffmpeg_exe(),"-nostdin","-v","error","-ss",str(start-pre),
          "-t",str(pre+34*speed+.65),"-i",str(file),"-map","0:a:0","-vn","-ac","2",
          "-af",",".join(filt),"-ar",str(RATE),"-f","f32le","pipe:1"]
    pcm=subprocess.run(args,stdout=subprocess.PIPE,check=True).stdout
    i=round(pre/speed*RATE)
    audio=np.frombuffer(pcm,"<f4").reshape(-1,2)[i:i+34*RATE].copy()
    if len(audio)!=34*RATE or not np.isfinite(audio).all():
        raise ValueError("变速后不足连续 34 秒或采样异常，请给原曲多留半秒余量")
    def ramp(first,last):
        t=np.clip((np.arange(len(audio),dtype=np.float64)/RATE-first)/(last-first),0,1)
        return t*t*(3-2*t)
    audio *= (ramp(0,.006)*(1-ramp(989/30,1018/30)))[:,None]
    peak=float(np.abs(audio).max())
    if peak<1e-5:
        raise ValueError("音轨无有效信号")
    audio *= min(.93/peak,10**(a.get("gain_db",-1)/20))
    with wave.open(str(dest),"wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(np.rint(audio*32767).astype("<i2").tobytes())

def encode(cfg,files,finish,target,audio):
    args=[imageio_ffmpeg.get_ffmpeg_exe(),"-v","error","-nostdin","-n","-filter_threads","2",
          "-f","rawvideo","-pix_fmt","bgr24","-s",f"{finish.w}x{finish.h}","-framerate","30",
          "-i","pipe:0","-i",str(audio),"-map","0:v:0","-map","1:a:0","-map_metadata","-1",
          "-vf","scale=out_color_matrix=bt709,setsar=1","-c:v","libx264","-pix_fmt","yuv420p",
          "-threads:v","4","-preset","fast","-crf","16.5" if finish.w>=1280 else "20","-g","60",
          "-color_primaries","bt709","-colorspace","bt709","-color_trc","bt709",
          "-c:a","aac","-b:a","256k","-ar","44100","-movie_timescale","44100","-movflags","+faststart",str(target)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        with contextlib.closing(stream(cfg,files,finish)) as frames:
            for k,im in enumerate(frames):
                proc.stdin.write(im.tobytes())
                if k in [0,305,609,700,829,1019]:
                    print(f"{k+1}/{FRAMES}",flush=True)
        proc.stdin.close()
        if proc.wait():
            raise ValueError("FFmpeg 编码失败")
