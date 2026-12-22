"""Make a single offline HTML file from the editable HTML and JavaScript."""
from pathlib import Path
r=Path(__file__).resolve().parent
s=(r/'viewer.html').read_text().replace('<script src="viewer.js"></script>',
 '<script>\n'+(r/'viewer.js').read_text()+'\n</script>')
(r/'Lab.html').write_text(s)
print('Wrote Lab.html')
