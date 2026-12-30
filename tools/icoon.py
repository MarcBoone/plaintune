"""Tekent het app-icoon opnieuw. Nodig: pip install cairocffi pillow"""
import cairocffi as c, io, math
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parent.parent
S=1024;s=c.ImageSurface(c.FORMAT_ARGB32,S,S);x=c.Context(s)
a,b,w,r=100,100,824,185
x.arc(a+w-r,b+r,r,-math.pi/2,0);x.arc(a+w-r,b+w-r,r,0,math.pi/2);x.arc(a+r,b+w-r,r,math.pi/2,math.pi);x.arc(a+r,b+r,r,math.pi,1.5*math.pi);x.close_path()
g=c.LinearGradient(0,100,0,924);g.add_color_stop_rgb(0,.13,.24,.21);g.add_color_stop_rgb(1,.05,.09,.08);x.set_source(g);x.fill()
x.set_source_rgb(1,.49,.36)
# nootkop, stok en vlag
x.save();x.translate(436,694);x.rotate(-.36);x.scale(128,94);x.arc(0,0,1,0,2*math.pi);x.restore();x.fill()
x.rectangle(510,250,46,430);x.fill()
x.move_to(510,250);x.line_to(556,250);x.curve_to(566,366,722,398,716,540)
x.curve_to(714,584,698,618,676,646);x.curve_to(694,540,640,476,556,452);x.line_to(510,452);x.close_path();x.fill()
b=io.BytesIO();s.write_to_png(b);b.seek(0);im=Image.open(b)
im.save(ROOT/'mac/noot.icns');im.resize((256,256),1).save(ROOT/'speler/icon.png')
