"""Small data-only interface to the two-axis book. No eval, scripts or remote assets."""
import json
import math
import re
from pathlib import Path

# Each knot is (height, radius in mm). In-between slices are cut from a
# piecewise linear surface of revolution on both families of moving ribs.
PROFILES = {
    "balloon": [(0,8),(14,9),(16,8),(22,7),(26,8),(34,16),(43,23),(55,29),
                (65,31),(73,30),(82,26),(89,20),(94,11),(96,4),(100,2)],
    "fir": [(0,7),(13,6),(14,30),(43,15),(44,26),(68,11),(69,18),(99,1.4)],
    "lighthouse": [(0,19),(9,19),(10,14),(56,10),(59,15),(63,15),
                   (64,9),(81,9),(82,13),(91,3),(98,1.7)],
    "observatory": [(0,26),(9,28),(12,23),(24,23),(27,31),(31,31),
                    (35,24),(40,23),(49,19),(56,12),(61,5),(65,5),
                    (66,13),(68,12),(69,9),(73,7),(74,17),(76,24),
                    (78,11),(84,9),(89,5),(91,2),(100,1.6)],
    "lantern": [(0,22),(4,24),(9,17),(16,10),(20,10),(23,24),(29,29),
                (36,25),(51,24),(61,25),(64,30),(68,28),(80,14),(85,8),
                (87,12),(91,6),(98,1.75)],
    "bell": [(0,8),(13,9),(15,28),(18,30),(22,28),(26,24),(36,20),(54,18),
             (66,15),(73,9),(75,4),(80,6),(86,2)],
    "rocket": [(0,12),(9,15),(13,10),(16,12),(18,14),(50,15),(71,13),
               (87,8),(100,1.5)],
}
# shadow, primary, secondary, foliage, reflection, gold, pale gold, highlight
PALETTES = {
    "river": ["071933","0b2449","113f6b","058873","74dfaf","efad40","ffe49c","fff9e4"],
    "midnight": ["100e35","1e1c52","373391","3854be","74e1f9","eda954","ffdf92","fff2d5"],
    "aurora": ["051939","092c4b","12657e","188c85","68f2cf","d5ad61","ffedd2","f3feff"],
    "carmine": ["320f32","501439","852740","b34253","ff9b72","eca23d","ffe49e","fff7e6"],
    "porcelain": ["081d48","1c3b77","2369aa","4b8cac","93ddf7","d59931","ffe19d","fffef1"],
}
PROMPTS = {
    "garden": ("The River of Life", "river", "swans", "garden|river|tree|bloom|swan|paradise|eden"),
    "balloon": ("The Sky Regatta", "midnight", "boats", "balloon|regatta|aerostat|skyship"),
    "fir": ("Winter's First Light", "aurora", "pines", "christmas|winter|fir|evergreen|snow"),
    "observatory": ("The Star Keeper", "midnight", "pines", "observatory|saturn|astronom|planet|galaxy"),
    "lighthouse": ("A Light to Come Home To", "porcelain", "boats", "lighthouse|harbor|harbour|beacon"),
    "lantern": ("Lantern Festival", "carmine", "boats", "lantern|pagoda|festival"),
    "bell": ("A Golden Hour", "carmine", "swans", "bell|wedding"),
    "rocket": ("Beyond the Moon", "midnight", "pines", "rocket|spaceship|spaceflight"),
}
FOREGROUNDS = ["boats", "pines", "swans"]
FIELDS = {"version","title","subject","palette","foreground","density","greeting","profile",
          "tower_heights_mm","stock_mm","gap_mm","colors","subtitle","min_parts","skyline","border","volumes"}
GRID = [17,17,17,16,16,14,13,10,9,8,7,6,6,6,5,4,4,2]
PLOTS = [(10,1,2),(13,0,1),(15,1,1),(8,2,1),(10,4,1),(12,3,1),(14,2,1),(12,5,1),(9,6,1),(16,0,1)]
DEFAULT_TOWERS = [81,49,37,51,43,57,48,33,37,25]
ROOT = Path(__file__).resolve().parent


def require(ok, message):
    if not ok:
        raise ValueError(message)


def numeric(n, lo, hi, label):
    require(type(n) in (int, float) and math.isfinite(n) and lo <= n <= hi,
            f"{label} must be a finite number in [{lo}, {hi}].")
    return n


def words(s, limit, label):
    require(isinstance(s,str) and 0<len(s.strip())<=limit and
            re.fullmatch(r"[A-Za-z0-9 À-ÿ’'.,!&?()–—·-]+",s) is not None,
            f"{label} needs 1 to {limit} printable Latin characters.")
    return s.strip()


def from_prompt(prompt):
    # This local shorthand chooses a named motif. The AI handles free language.
    # Do not convert an unknown subject to a renamed copy of an unrelated card.
    body = re.sub(r'"[^"]*"', '', prompt.lower())
    match = [k for k,v in PROMPTS.items() if re.search(r'\b(?:'+v[3]+r')\w*\b',body)]
    if 'garden' in match and len(match)>1:
        match.remove('garden')
    require(len(match)==1, f"Choose one subject from {list(PROMPTS)} or supply a custom profile. Matched {match}.")
    src={"subject":match[0]}
    title=re.search(r'"([^"]+)"',prompt)
    if title: src["title"]=title.group(1)
    for key, catalog in [("border",['lotus','crystal','celestial']),("foreground",FOREGROUNDS),("palette",PALETTES),("density",["grand","selective"])]:
        hits=[m for m in catalog if re.search(r'\b'+m+r'\b',body)]
        if len(hits)>1: raise ValueError("Conflicting "+key+" values. Choose one.")
        if hits: src[key]=hits[0]
    if re.search(r'\b(denser|dense|elaborate|maximum)\b',body):
        src.setdefault('density','grand')
    return validate(src)


def validate(obj):
    require(type(obj) is dict,"Expected a JSON object.")
    extra=set(obj)-FIELDS
    require(not extra, "Unknown keys "+repr(sorted(extra)))
    require(type(obj.get('version',1)) is int and obj.get('version',1)==1,"Unsupported version.")
    sub=obj.get("subject")
    require(isinstance(sub,str) and (sub in PROMPTS or sub in ("custom","sculpture")),"Missing or unsupported subject. Use a preset or custom.")
    title,pal,front,_=PROMPTS.get(sub,("Custom sculpture","midnight","boats",""))
    new={"version":1,"subject":sub}
    for key,default,allowed in [("palette",pal,PALETTES),("foreground",front,FOREGROUNDS),
                                ("density","selective" if sub=="garden" else "grand",("selective","grand"))]:
        value=obj.get(key,default)
        require(type(value) is str and value in allowed,f"Invalid {key}. Choose from {list(allowed)}.")
        new[key]=value
    new['border']=obj.get('border',{'fir':'crystal','observatory':'celestial','rocket':'celestial'}.get(sub,'lotus'))
    require(new['border'] in ('lotus','crystal','celestial'),"Choose lotus, crystal or celestial.")
    new["title"]=words(obj.get("title",title),32,"title")
    new["subtitle"]=words(obj.get("subtitle","A paper garden" if sub=="garden" else "A world in paper"),25,"subtitle")
    msg=obj.get("greeting",["May you flourish","in every season."] if sub=="garden" else ["Wherever you go,","carry the light."])
    require(type(msg) is list and len(msg)==2,"greeting must be two strings, one per page.")
    new["greeting"]=[words(s,30,"greeting") for s in msg]
    new['colors']=obj.get('colors',PALETTES[new['palette']])
    require(type(new['colors']) is list and len(new['colors'])==8 and
            all(isinstance(c,str) and re.fullmatch('[0-9a-fA-F]{6}',c)for c in new['colors']),
            "colors requires eight six-digit RGB strings.")
    new['colors']=[v.lower()for v in new['colors']]
    def lum(c):
        rgb=[int(c[i:i+2],16)/255 for i in [0,2,4]]
        return sum(v*(n/12.92 if n<=.04045 else ((n+.055)/1.055)**2.4)
                   for n,v in zip(rgb,[.2126,.7152,.0722]))
    require((.05+lum(new['colors'][7]))/(.05+lum(new['colors'][0]))>=4.5,
            "Choose a brighter highlight or darker ground for legible cover text.")
    if sub=="sculpture":
        from importlib import import_module
        module=import_module(".volumes",__package__) if __package__ else import_module("volumes")
        new["volumes"]=module.validate_volumes(obj.get("volumes"))
    else:
        require("volumes" not in obj,"Use subject sculpture for a free composition.")
    if sub=="custom":
        prof=obj.get("profile")
        require(type(prof) is list and 4<=len(prof)<=40,"Supply 4–40 profile knots [height_mm, radius_mm].")
        last=-1
        for pair in prof:
            require(type(pair) is list and len(pair)==2,"Each knot is [height, radius].")
            z=numeric(pair[0],0,103,"height")
            numeric(pair[1],1.4,31,"radius")
            require(z-last>=1,"Knot heights must increase by at least 1 mm.")
            last=z
        require(prof[0][0]==0 and last>=42 and max(p[1] for p in prof)>=16,
                "Support the profile at 0 mm. Reach 42 mm high and 16 mm in radius.")
        new["profile"]=prof
    else:
        require("profile" not in obj,"Choose subject custom to use your own profile.")
    require(not ("skyline" in obj and "tower_heights_mm" in obj),"Use either skyline or tower_heights_mm.")
    if "skyline" in obj:
        plots=obj["skyline"]
        require(type(plots) is list and 1<=len(plots)<=12,"Use 1–12 paired tower plots.")
    else:
        heights=obj.get("tower_heights_mm",DEFAULT_TOWERS)
        require(type(heights) is list and len(heights)==10,"Supply ten tower heights.")
        plots=[list(spot)+[h] for spot,h in zip(PLOTS,heights)]
    taken=set()
    for plot in plots:
        require(type(plot) is list and len(plot)==4,"Each plot is [i, j, span, total_height_mm].")
        i,j,n,h=plot
        require(all(type(t) is int for t in (i,j,n)) and n in (1,2) and 8<=i<=17-n
                and 0<=j and j+n<=min(i,GRID[i+n]),f"Tower outside the skyline zone {plot}.")
        numeric(h,24,94,"tower height")
        for x,y in ((i,j),(j,i)):
            for p in range(x,x+n):
                for q in range(y,y+n):
                    require((p,q) not in taken and all((p+u,q+v)not in taken for u,v in
                            [(-1,0),(1,0),(0,-1),(0,1)]),f"Overlapping or shared tower wall at {plot}.")
            taken.update((p,q)for p in range(x,x+n)for q in range(y,y+n))
    new['skyline']=plots
    new["stock_mm"]=numeric(obj.get("stock_mm",.08),.04,.4,"stock_mm")
    if "gap_mm" in obj: new["gap_mm"]=numeric(obj["gap_mm"],.1,25,"gap_mm")
    new["min_parts"]=numeric(obj.get("min_parts",0),0,275,"min_parts")
    require(type(new['min_parts']) is int, "min_parts must be integral.")
    return new


def read():
    return validate(json.loads((ROOT/'design.json').read_text()))


def palette(cfg):
    colors=cfg['colors']
    pairs=dict(zip(PALETTES['river'],colors))
    if colors!=PALETTES['river']:
        pairs.update({"066371":colors[3],"0b667a":colors[2],"038a87":colors[3],
                      "58c7c3":colors[4],"004e4c":colors[1],"74dfaf":colors[4]})
    return pairs
