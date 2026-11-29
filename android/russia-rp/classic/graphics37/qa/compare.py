"""Place the same server-controlled daylight and sunset cameras side by side."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

before, after, target = map(Path, sys.argv[1:])
sheet = Image.new('RGB',(1440,902),(23,26,32))
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',23)
for col, (directory, version) in enumerate(((before,'1.7.36'),(after,'HD 1.7.37'))):
    for row, (frame, label) in enumerate(((1,'День'),(4,'Вечер'))):
        x, y = col*720, row*451
        draw.text((x+14,y+9),f'{version}  ·  {label}',font=font,fill='white')
        with Image.open(directory/f'scene-{frame}.png') as image:
            sheet.paste(image.convert('RGB').resize((720,405),Image.Resampling.LANCZOS),(x,y+46))
sheet.save(target,quality=93)
