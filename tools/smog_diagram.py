from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
p=Path(__file__).resolve().parents[1]; im=Image.new('RGB',(1920,1080),'#06192e');d=ImageDraw.Draw(im)
f=lambda s:ImageFont.truetype(str(p/'11_TEMPLATES/fonts/Manrope.ttf'),s)
# Labels deliberately fit the central portrait-safe column.
d.text((960,145),'TEMPERATURE INVERSION',font=f(35),fill='#fff0d2',anchor='mm')
d.rounded_rectangle((570,220,1350,425),20,fill='#584c3c',outline='#d9b56d',width=3)
d.text((960,300),'Warmer air above',font=f(32),fill='#fff0d2',anchor='mm')
d.text((960,360),'Restricts vertical mixing',font=f(26),fill='#d9b56d',anchor='mm')
d.rounded_rectangle((570,445,1350,820),20,fill='#123d5d',outline='#83d4ff',width=3)
d.text((960,500),'Cold air near the ground',font=f(29),fill='#fff0d2',anchor='mm')
d.text((960,560),'Smoke and fog accumulate',font=f(26),fill='#83d4ff',anchor='mm')
for x,h in [(650,95),(800,130),(980,100),(1170,145)]:
 d.rectangle((x,780-h,x+85,780),fill='#06192e',outline='#d9b56d',width=2)
 d.rectangle((x+50,745-h,x+68,770-h),fill='#d9b56d')
 for y in [650,620]:d.arc((x+40,y-10,x+110,y+15),180,350,fill='#d9b56d',width=3)
d.line((610,782,1310,782),fill='#d9b56d',width=2)
d.text((960,875),'Schematic · not to scale',font=f(25),fill='#d9b56d',anchor='mm')
im.save(p/'05_GENERATED_IMAGES/GREAT_SMOG_1952/inversion.png')
