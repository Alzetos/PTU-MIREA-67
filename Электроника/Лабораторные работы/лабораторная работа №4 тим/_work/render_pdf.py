from pathlib import Path
import pypdfium2 as pdfium
from PIL import Image,ImageDraw
p=Path(__file__).parent/'render';pdf=pdfium.PdfDocument(p/'report.pdf')
ims=[]
for i,page in enumerate(pdf):
 im=page.render(scale=1.4).to_pil().convert('RGB');im.save(p/f'page-{i+1}.png');ims.append(im)
print('pages',len(ims))
w=ims[0].width;h=ims[0].height
sheet=Image.new('RGB',(w*2,h*((len(ims)+1)//2)),'white')
for i,im in enumerate(ims):sheet.paste(im,((i%2)*w,(i//2)*h))
sheet.save(p/'contact.png')
