import base64,json
from pathlib import Path
root=Path(__file__).resolve().parent
sources=root.parent/'evidence'
def read(src):
 return json.loads((sources/src).read_text())
def embed(pattern):
 return base64.b64encode(next((root.parent/"examples").glob(pattern)).read_bytes()).decode()
def row(name,size,item):
 return (f'<tr class="{("best" if item.get("screen_pass") else "")}"><td>{name}</td>'
       f'<td>{size/1e6:.2f}</td><td>{item["ppl"]:.2f}</td><td>{item["arc"]["correct"]}</td></tr>')
main=read("report.json")
names={'reference':'Original','uniform3':'3-bit','uniform4':'4-bit','mixed4':'Mixed 4','uniform4_repair':'4 + repair','mixed4_repair':'Mixed 4 + repair','uniform6':'6-bit','uniform8':'8-bit'}
def table(data,sizes,keys):
 return ('<table><thead><tr><th>Model</th><th>MB</th><th>Perplexity</th><th>Correct<br>of 192</th></tr></thead><tbody>'+
 ''.join(row(names.get(k,k.replace("_repair"," + repair").replace("mixed","Mixed ")),sizes[k],data[k]) for k in keys)+'</tbody></table>')
head=f"""<section class="results">
<h2>Compressing SmolLM2</h2>
<p>Here the model stays the same. We varied how much space each of its 211 matrices received. The 8-bit package was the only one to pass the first screen.</p>
{table(main["results"],main["sizes"],names.keys())}
<p class="note">Lower perplexity means better text prediction. The last column counts ARC-Easy science questions answered correctly. Each model saw the same 8,192 WikiText-2 predictions and 192 questions.</p>
<details><summary>Where error correction helped and hurt</summary>
<p>At 73.75 MB, mixed precision with correction reduced perplexity by 28.1% compared with plain 4-bit encoding. It also dropped from 116 to 111 correct science answers. Mixed precision alone got 123. No 4-bit option passed the screen.</p>
<p>To pass, the upper 95% interval bound for the perplexity increase had to stay within 3%, the lower bounds for accuracy changes within 1 percentage point on text and 3 points on science, and agreement with the original next-token choice at least 90%.</p>
<p>The reference is the BF16 model file plus its tokenizer and configuration. Each candidate includes those two files, all encoded parameters, scales, headers and notices. Scores cover a small sample of English text and science questions. General reasoning and safety behavior remain untested.</p>
<a href="https://github.com/74127418528426leo-del/Test/actions/runs/{main["run"]}">Open compression run</a></details>
</section>"""
if (sources/'guard.json').exists():
 follow=read('guard.json')
 head+=f"""<section class="results"><h2>Fresh examples</h2>
 <p>The follow-up gave more space to especially sensitive matrices. It used a different set of 8,192 next-token predictions and 192 questions. Compare rows within this table. Highlighted candidates passed the same checks.</p>
 {table(follow["results"],follow["bytes"],["reference","uniform6",*follow["tested"][2:],"uniform8"])}
 <a href="https://github.com/74127418528426leo-del/Test/actions/runs/{follow["run"]}">Open follow-up run</a></section>"""
if (sources/'runtime.json').exists():
 perf=read('runtime.json')
 r=[f"""<tr><td>{names[item["variant"]]}</td><td>{mode.capitalize()}</td><td>{item[mode]["peak_rss_kib_linux"]/1024:.1f}</td><td>{item[mode]["median_tokens_s"]:.2f}</td></tr>""" for item in perf["records"] for mode in ("dense","packed")]
 rebuild_note = (' The mixed 4-bit build differed byte for byte from the original experiment. Its speed results refer to a rebuilt package.' if any(not r["matches_original"] for r in perf["records"]) else ' The hashes matched the tested files.')
 head+=f"""<section class="results"><h2>Memory and speed</h2>
 <p>Two readers used the same compressed file. The dense reader expanded the weights to 32-bit numbers. The packed reader decoded groups during computation.</p>
 <table><thead><tr><th>File</th><th>Reader</th><th>Peak MiB</th><th>Tokens/s</th></tr></thead><tbody>{''.join(r)}</tbody></table>
 <p class="note">Each result is the median of three passes over a fixed 64-token stream on one CPU thread. Peak memory includes loading. Performance will depend on the processor and context length.</p>
 <details><summary>Processor and verification</summary><p>{perf['cpu']}. Both readers were checked against PyTorch using the same compressed weights. This compares implementations separately from the model quality test.{rebuild_note}</p>
 <a href="https://github.com/74127418528426leo-del/Test/actions/runs/{perf['run']}">Open decoder run</a></details></section>"""
s=(root/'report.html').read_text().replace('__LARGE__',head).replace('__ENGINE__',(root/'next.js').read_text()).replace('__MEDIUM__',embed('*medium*.obl')).replace('__TIGHT__',embed('*tight*.obl'))
assert '__LARGE__' not in s
Path('Orchestra-Results.html').write_text(s)
