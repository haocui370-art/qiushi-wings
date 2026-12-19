"""Build a 34s school emblem short. Run with --help for commands."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
from timeline import SEQUENCE, MAIN, FPS, FRAMES, RATE, ROLES

BASE = Path(__file__).resolve().parents[1]

def verify(path):
    import av, numpy as np
    with av.open(str(path)) as c:
        if len(c.streams)!=2 or not c.streams.video or not c.streams.audio:
            raise ValueError("需各一条音视频轨")
        s,a=c.streams.video[0],c.streams.audio[0]
        s.thread_count=3
        if s.width*9!=s.height*16 or s.average_rate!=FPS or s.codec.name!="h264" or s.pix_fmt!="yuv420p":
            raise ValueError("请检查横版比例、帧率与 H.264 yuv420p 编码")
        if not a.duration or abs(float(a.duration*a.time_base)-34)>.024 or a.rate!=RATE or a.codec.name!="aac" or a.channels!=2:
            raise ValueError("需要 34 秒、44.1 kHz 双声道 AAC")
        changes=[]
        n=0
        for f in c.decode(s):
            if abs(f.time-n/FPS)>.0005:
                raise ValueError(f"第 {n} 帧时间戳不连续")
            if 927<=n<=987 or n==1019:
                small=f.reformat(160,90,format="gray").to_ndarray().astype("float32")
                if 927<n<=987:
                    changes.append(float(np.abs(small-old).mean()))
                old=small
            n+=1
        if n!=FRAMES or float(old.mean())>5 or abs(float(s.duration*s.time_base)-34)>.001:
            raise ValueError("请检查帧数、时长或黑场淡出")
        report=dict(size=[s.width,s.height],fps=FPS,frames=n,seconds=34,audio_hz=a.rate,
                    night_frame_delta=round(float(np.mean(changes)),4))
    with av.open(str(path)) as c:
        x=np.concatenate([f.to_ndarray() for f in c.decode(audio=0)],axis=1)
        if x.shape[1]<34*RATE-1 or np.max(np.abs(x))<.0001:
            raise ValueError("音频不足或整轨静音")
        report["audio_end_rms"]=round(float(np.sqrt(np.mean(x[:,33*RATE+int(.97*RATE):34*RATE]**2))),6)
    if report["night_frame_delta"]<.08 or report["audio_end_rms"]>.01:
        print("提示 请人工复看片尾运动或音频淡出")
    print(json.dumps(report,ensure_ascii=False))

def main():
    parser=argparse.ArgumentParser(description="求是之翼 · 固定圆环短片")
    sub=parser.add_subparsers(dest="action",required=True)
    for name in ("init","check","render","verify"):
        p=sub.add_parser(name)
        p.add_argument("path",type=Path,help="工程 JSON，verify 时传入 MP4")
        if name=="render":
            p.add_argument("output",type=Path)
            p.add_argument("--width",type=int,default=1920,choices=(320,640,1280,1920))
    args=parser.parse_args()
    path=args.path.resolve()
    if args.action=="verify":
        verify(path)
        return
    if args.action=="init":
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as f:
            f.write((BASE/"assets/project.json").read_bytes())
        print(path)
        for key,(start,end) in MAIN.items():
            print(key,ROLES[key],f"{(end-start)/FPS:.3f}s")
        return
    from media import inspect_project, audio_master, encode
    from composite import Finish
    width=getattr(args,"width",1920)
    cfg,files,masks=inspect_project(path,width)
    finish=Finish(width,masks)
    if args.action=="check":
        print("素材、时长和配置预检通过")
        return
    out=args.output.resolve()
    if out.suffix.lower()!=".mp4" or out.exists():
        raise ValueError("请指定新的 .mp4 输出路径，已有文件不会被覆盖")
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        audio=Path(tmp)/"master.wav"
        movie=Path(tmp)/"movie.mp4"
        audio_master(files["audio"],cfg["audio"],audio)
        encode(cfg,files,finish,movie,audio)
        verify(movie)
        if out.exists():
            raise FileExistsError(out)
        movie.rename(out)
        print(out)

if __name__=="__main__":
    try:
        main()
    except Exception as e:
        sys.exit(f"未完成 · {e}")
