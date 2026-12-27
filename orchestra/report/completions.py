"""Recover the text of the sampled output IDs from the original byte-level tokenizer."""
from pathlib import Path
import argparse
import ast
import json
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from reference import digest
from progressive import EXPECTED


def examples(src,doc):
    tokenizer=src/'tokenizer.json'
    if digest(tokenizer)!=EXPECTED['tokenizer.json']:
        raise ValueError('incorrect tokenizer')
    data=json.loads(tokenizer.read_text())
    if data['decoder']['type']!='ByteLevel':
        raise ValueError('unexpected decoder')
    words={i:w for w,i in data['model']['vocab'].items()}
    printable=set(range(33,127))|set(range(161,173))|set(range(174,256))
    table={chr(i):i for i in printable}
    table.update({chr(256+p):i for p,i in enumerate(sorted(set(range(256))-printable))})
    def decode(seq):
        chars=''.join(words[i] for i in seq)
        return bytes(table[c] for c in chars).decode('utf8',errors='replace')
    tree=ast.parse((ROOT/'strict/generate.py').read_text())
    expected=next(ast.literal_eval(node.value) for node in tree.body
                  if isinstance(node,ast.Assign) and node.targets[0].id=='PROMPTS')+doc['extra']
    samples=[]
    for x,p in zip(doc['reference']['samples'],expected,strict=True):
        if decode(x['input'])!=p:
            raise ValueError('input token round-trip failed')
        samples.append(dict(prompt=p,output=decode(x['ids']),ids=x['ids']))
    return dict(tokenizer=digest(tokenizer),run=doc['run'],samples=samples)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    args=cli.parse_args()
    print(json.dumps(examples(args.source,json.loads((ROOT/'evidence/comparison.json').read_text())),
                     ensure_ascii=False,indent=2))
