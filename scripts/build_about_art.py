"""Draw the field guide plate and share card from the published Freetown model."""
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root=Path(__file__).resolve().parents[1]
rows=json.loads((root/"data/freetown_syntax.geojson").read_text())["features"]
l,b,r,t=-13.31,8.38,-13.15,8.51
W,H=760,592
im=Image.new("RGB",(W,H),"#ffffff")
d=ImageDraw.Draw(im)
font_root=Path("/usr/share/fonts/truetype/dejavu")
def font(size,f="DejaVuSans.ttf"):
    return ImageFont.truetype(str(font_root/f),size)
def xy(lon,lat):
    return (43+(lon-l)/(r-l)*(W-86),28+(t-lat)/(t-b)*(H-59))
for i in range(11):
    x=43+i*(W-86)/10
    d.line((x,28,x,H-31),"#e5e5e5")
for i in range(9):
    y=28+i*(H-59)/8
    d.line((43,y,W-43,y),"#e5e5e5")
# Use the saved network geometry only. No value colours or inferred geometry.
for f in rows:
    geom=f["geometry"]
    positions=[xy(*pt[:2]) for pt in geom["coordinates"]]
    if len(positions)>1:
        d.line(positions,"#303030",width=1)
d.rectangle((43,28,W-43,H-31),outline="#777777",width=1)
for x,y,tx in [(43,H-22,"13.31° W"),(W-43,H-22,"13.15° W"),(47,9,"8.51° N")]:
    d.text((x,y),tx,font=font(11),fill="#333333",anchor="rt" if x>W/2 else "lt")
d.text((W-54,42),"N",font=font(13),fill="#222222",anchor="mm")
d.line((W-54,53,W-54,78),fill="#222222",width=1)
d.polygon([(W-54,55),(W-59,66),(W-49,66)],fill="#222222")
d.text((52,39),"01 / FREETOWN",font=font(13,"DejaVuSans-Bold.ttf"),fill="#222222")
im.save(root/"freetown-field-map.webp",quality=82,method=6)
card=Image.new("RGB",(1200,630),"#ffffff")
dc=ImageDraw.Draw(card)
dc.rectangle((21,21,1178,608),outline="#777777",width=2)
for i in [28,601]:dc.line((29,i,1170,i),fill="#bfbfbf")
dc.text((78,103),"SLROADS  ·  SIERRA LEONE",font=font(24,"DejaVuSans-Bold.ttf"),fill="#303030")
title=font(63,"DejaVuSerif-Bold.ttf")
dc.text((74,163),"Sierra Leone",font=title,fill="#151515")
dc.text((74,248),"Open Mapping",font=title,fill="#151515")
dc.text((74,331),"Atlas",font=title,fill="#151515")
dc.line((78,446,545,446),fill="#888888")
dc.text((78,470),"Freetown urban analysis",font=font(26),fill="#222222")
dc.text((78,555),"Map data © OpenStreetMap contributors (ODbL)",font=font(13),fill="#333333")
card.paste(im.resize((580,452),Image.Resampling.LANCZOS),(593,97))
card.save(root/"slroads-field-guide.jpg",quality=87,optimize=True)
