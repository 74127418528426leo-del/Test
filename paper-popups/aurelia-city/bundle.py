"""Package the full-size print set and indexes for offline use."""
from pathlib import Path
import zipfile
R=Path(__file__).resolve().parent;O=R/'output'
import sys
dest=Path(sys.argv[1]) if len(sys.argv)>1 else O/'Aurelia_Print_Kit.zip'
files=sorted(O.glob('0*.pdf'))+[O/'10_Pilot.pdf',O/'Aurelia_Guide.pdf',O/'Assembly_index.csv',O/'Bay_index.csv',R/'Checks.json']
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for f in files:z.write(f,f.name)
 z.writestr('START_HERE.txt','Read Aurelia_Guide.pdf first. Print 10_Pilot.pdf at 100% on US Letter and measure the 25.4 mm bar.\nThe full city is 1,680 x 1,420 mm open. Walls are portrait, other sheets landscape.\nEnd panels, bridges and wheels are hand fitted at 180 degrees and removed before closing.\nThe model has not been physically assembled or closure tested.\n')
with zipfile.ZipFile(dest) as z:assert z.testzip() is None
print(dest, dest.stat().st_size)
