import sys
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
paths=[Path(p) for p in sys.argv[2:]]
sheet=Image.new('RGB',(1200,240*((len(paths)+2)//3)), '#06192e');draw=ImageDraw.Draw(sheet)
for i,p in enumerate(paths):
    im=Image.open(p).convert('RGB');im=ImageOps.contain(im,(390,205))
    x=(i%3)*400;y=(i//3)*240;sheet.paste(im,(x,y))
    draw.text((x+5,y+210),p.stem[:42],fill='#fff0d2')
sheet.save(sys.argv[1])
