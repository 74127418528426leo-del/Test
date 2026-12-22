"""Build the bookmarked combined print edition."""
from pathlib import Path
import fitz
R=Path(__file__).resolve().parent;out=R/'output'
names=['Guide','Base','Walls','Decks','Galleries','Boats','Caps','Drives']
doc=fitz.open();toc=[]
for name in names:
 toc.append([1,name,len(doc)+1])
 with fitz.open(out/(name+'.pdf')) as part:doc.insert_pdf(part)
doc.set_toc(toc);doc.set_metadata({'title':'Azure Meridian | Full print kit','author':'Paper pop-up workshop'})
doc.save(out/'Azure_Liner.pdf',garbage=4,deflate=True);doc.close()
print('Combined print edition written.')

