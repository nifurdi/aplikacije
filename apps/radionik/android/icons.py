from PIL import Image, ImageDraw
import os, math
os.makedirs("res", exist_ok=True)
S = 4  # supersampling

def canvas(px):
    return Image.new("RGBA", (px * S, px * S), (0, 0, 0, 0))

def save(img, px, name):
    img.resize((px, px), Image.LANCZOS).save(f"res/{name}.png", optimize=True)

def waves(d, cx, cy, r0, step, n, w, col, start=-50, end=50):
    for k in range(n):
        r = r0 + k * step
        for a0, a1 in ((start, end), (180 + start, 180 + end)):
            d.arc([cx - r, cy - r, cx + r, cy + r], a0, a1, fill=col, width=w)

# launcher icon: coral rounded square, white radio mast + waves
px = 192; im = canvas(px); d = ImageDraw.Draw(im); u = px * S
d.rounded_rectangle([0, 0, u - 1, u - 1], radius=int(u * .23), fill=(255, 90, 60, 255))
cx, cy = u / 2, u * .42
waves(d, cx, cy, u * .13, u * .1, 3, int(u * .045), (255, 255, 255, 255))
d.ellipse([cx - u * .06, cy - u * .06, cx + u * .06, cy + u * .06], fill="white")
d.polygon([(cx - u * .035, cy + u * .04), (cx + u * .035, cy + u * .04), (cx + u * .12, u * .84), (cx - u * .12, u * .84)], fill="white")
save(im, px, "icon")

W = (255, 255, 255, 255)
def small(name, draw):
    px = 96; im = canvas(px); d = ImageDraw.Draw(im); draw(d, px * S); save(im, px, name)

def note(d, u):
    cx, cy = u / 2, u * .44
    waves(d, cx, cy, u * .17, u * .14, 2, int(u * .075), W)
    d.ellipse([cx - u * .09, cy - u * .09, cx + u * .09, cy + u * .09], fill=W)
    d.polygon([(cx - u * .05, cy + u * .06), (cx + u * .05, cy + u * .06), (cx + u * .14, u * .9), (cx - u * .14, u * .9)], fill=W)
def play(d, u): d.polygon([(u * .3, u * .2), (u * .3, u * .8), (u * .8, u * .5)], fill=W)
def pause(d, u):
    d.rectangle([u * .27, u * .2, u * .43, u * .8], fill=W); d.rectangle([u * .57, u * .2, u * .73, u * .8], fill=W)
def nxt(d, u):
    d.polygon([(u * .2, u * .22), (u * .2, u * .78), (u * .62, u * .5)], fill=W); d.rectangle([u * .65, u * .22, u * .78, u * .78], fill=W)
def prv(d, u):
    d.polygon([(u * .8, u * .22), (u * .8, u * .78), (u * .38, u * .5)], fill=W); d.rectangle([u * .22, u * .22, u * .35, u * .78], fill=W)
def close(d, u):
    w = int(u * .12)
    d.line([u * .25, u * .25, u * .75, u * .75], fill=W, width=w); d.line([u * .75, u * .25, u * .25, u * .75], fill=W, width=w)

for n, f in [("ic_note", note), ("ic_prev", prv), ("ic_play", play), ("ic_pause", pause), ("ic_next", nxt), ("ic_close", close)]:
    small(n, f)
print(sorted(os.listdir("res")))
