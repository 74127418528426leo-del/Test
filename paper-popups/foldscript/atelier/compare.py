#!/usr/bin/env python3
"""Describe differences within the same crease family. No invention score."""
import argparse
import json
from pathlib import Path
from atelier import verify, read
from shapely import Polygon
import math


def shapes(path):
    model=read(path/'garden.json')
    pieces={}
    for r in model['parts']+model['banks']['parts']:
        q=r['body']
        pieces[r['id']]=Polygon(q[0],q[1:])
    for r in model['roofs']:
        side=8*math.sqrt(2)*r['n']
        ridge=math.hypot(r['h'],side/math.sqrt(2))
        d=side**2/(2*ridge)
        x=math.sqrt(side**2-d**2)
        pieces[r['id']]=Polygon([(0,0),(x,d),(0,ridge),(-x,d)])
    return pieces


def edges(path):
    graph=read(path/'assembly.json')['neighbors']
    return {tuple(sorted((a,b)))for a in graph for b in graph[a]}


def compare(a,b):
    left,right=verify(a),verify(b)
    source,target=shapes(a),shapes(b)
    common=source.keys() & target.keys()
    changes={}
    for code in sorted(common):
        delta=source[code].symmetric_difference(target[code]).area
        if delta>.001:
            changes[code]=round(delta,3)
    before,after=edges(a),edges(b)
    return dict(source=left['model'],target=right['model'],
                part_counts=[len(source),len(target)],
                pieces_added=sorted(target.keys()-source.keys()),
                pieces_removed=sorted(source.keys()-target.keys()),
                matched_ids_with_new_contours=len(changes),
                largest_changed_areas_mm2=sorted(changes.items(),key=lambda r:-r[1])[:10],
                named_joint_pairs_added=len(after-before),named_joint_pairs_removed=len(before-after),
                peak_sampled_layers=[left['overlap_layers'],right['overlap_layers']],
                limitation="ID-aligned local contours and named edges only. No equivalence, global novelty or physical inference.")


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("before",type=Path)
    p.add_argument("after",type=Path)
    args=p.parse_args()
    print(json.dumps(compare(args.before,args.after),indent=2))
