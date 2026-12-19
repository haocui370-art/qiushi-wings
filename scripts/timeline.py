"""34 s, 30 fps. Intervals are [first frame, stop frame)."""
from math import isfinite

FPS, FRAMES, RATE = 30, 1020, 44100
# A flash uses an interior action (relative position) unless flash_start was supplied.
SEQUENCE = [
    ("book", 0, 94, None), ("sun", 94, 165, None),
    ("tree", 165, 232, None), ("wings", 232, 306, None),
    ("oars", 306, 430, None), ("orb_a", 430, 467, None),
    ("orb_b", 467, 509, None), ("flock", 509, 610, None),
    ("book", 610, 617, .40), ("sun", 617, 625, .86),
    ("tree", 625, 632, .42), ("wings", 632, 636, .79),
    ("oars", 636, 640, .16), ("orb_a", 640, 644, .83),
    ("orb_b", 644, 657, .66),
    ("hero", 648, 711, None), ("day", 688, 788, None),
    ("lake", 765, 832, None), ("gate", 817, 918, None),
    ("night", 897, 1020, None)
]
MAIN = {key: (a, b) for key, a, b, pos in SEQUENCE if pos is None}
HITS = {"hero": 701, "gate": 830}
ROLES = dict(zip(MAIN, ["开卷或第一组轮廓", "光源与屋檐", "树杈", "蝶翼", "双桨",
                         "球灯中景", "球灯近景", "雁阵或同形群体", "压轴实拍", "白云航拍",
                         "湖面晚霞", "亮灯", "动态夜景"]))

def smooth(k, a, b):
    t = max(0., min(1., (k-a)/(b-a)))
    return t*t*(3-2*t)

def num(value, label, low=0, high=float("inf")):
    if type(value) not in (float, int) or not isfinite(value) or not low <= value <= high:
        raise ValueError(f"{label} 数值无效 {value!r}，允许范围 [{low}, {high}]")
    return value

def span(item, seg):
    """Source in-point and exclusive out-point, in seconds."""
    key, a, b, pos = seg
    speed = num(item.get("speed", 1), key+".speed", .01, 100)
    first, last = MAIN[key]
    t = num(item.get("start", 0), key+".start")
    if "hit" in item:
        if key not in HITS:
            raise ValueError("hit 仅适用于 hero 和 gate")
        t = num(item["hit"], key+".hit") - (HITS[key]-first)*speed/FPS
    if pos is not None:
        offset = min((last-first)*pos, last-first-(b-a))
        t = num(item.get("flash_start", t + speed*offset/FPS), key+".flash_start")
    if t < -1e-7:
        raise ValueError(f"{key} 的动作发生太早，请预留 {(HITS[key]-first)*speed/FPS:.3f} 秒前导")
    return max(0., t), max(0., t) + (b-a)*speed/FPS

def framing(item, seg, k):
    """Normalized camera center and cover zoom. Flashes inherit their parent position."""
    key, a, b, pos = seg
    f = (k-a)/max(1, b-a-1)
    if pos is not None:
        start, end = MAIN[key]
        f = min(1., pos+(k-a)/(end-start))
    left, right = item.get("from", [.5,.5,1]), item.get("to", item.get("from", [.5,.5,1]))
    if len(left) != 3 or len(right) != 3:
        raise ValueError(key+" 的 from/to 应为 [x,y,zoom]")
    for box in (left, right):
        num(box[0], key+".x", 0, 1)
        num(box[1], key+".y", 0, 1)
        num(box[2], key+".zoom", 1, 20)
    return [x+(y-x)*f*(1.4-.4*f) for x,y in zip(left,right)]
