from caps import *
m=make()
m['wallfaces']=[dict(b=b,poly=p) for b in B for p in polygons(wallpoly(b))]
m['caps']=makecaps()
Path('scene.json').write_text(json.dumps(m,separators=(',',':')))
print('Scene',len(m['wallfaces']),len(m['caps']))

