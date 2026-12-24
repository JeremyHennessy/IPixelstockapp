"""Rasterize the same 20 by 17 rising-line logo as the local dashboard."""
from PIL import Image, ImageDraw
img = Image.new('RGBA',(256,256))
d = ImageDraw.Draw(img)
d.rounded_rectangle((0,0,255,255),54,fill='#104f45')
for points in [[(1,15),(7,8),(11,11),(19,2)],[(12,2),(19,2),(19,9)]]:
    d.line([(28+x*10,43+y*10) for x,y in points],fill='#50e7b4',width=21,joint='curve')
img.save('MarketTape.ico',sizes=[(i,i) for i in (16,24,32,48,64,128,256)])
