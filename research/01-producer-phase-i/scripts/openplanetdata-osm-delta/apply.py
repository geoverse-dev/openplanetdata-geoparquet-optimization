#!/usr/bin/env python3
"""Apply guarded source edits to the existing checkout; no commits."""
import argparse
from pathlib import Path
import ast
parser=argparse.ArgumentParser(); parser.add_argument('repo',type=Path); a=parser.parse_args()
base=a.repo/'workflows'
helper=base/'utils/geoparquet_layout.py'
if helper.exists(): raise SystemExit('Helper already exists; refusing to overwrite')
changes={}
for name,old,new in [
 ('planet_geoparquet_dag.py','ORDER BY bbox.xmin, bbox.ymin, bbox.xmax, bbox.ymax','ORDER BY {SPATIAL_ORDER}'),
 ('utils/osm_subsets.py',"      AND ST_Intersects(ST_GeomFromGeoJSON('{geometry_json}'), geometry)","      AND ST_Intersects(ST_GeomFromGeoJSON('{geometry_json}'), geometry)\n    ORDER BY {SPATIAL_ORDER}")]:
 path=base/name; s=path.read_text()
 def replace(old,new):
  global s
  if s.count(old)!=1: raise SystemExit(f'{path}: expected exactly one occurrence of {old!r}')
  s=s.replace(old,new)
 replace(old,new)
 replace('PARQUET_VERSION v2','PARQUET_VERSION v2,\n        ROW_GROUP_SIZE {ROW_GROUP_SIZE}')
 if name.startswith('planet'):
  replace('SET preserve_insertion_order=false;','SET preserve_insertion_order=true;')
 else:
  s=s.replace('Insertion order is preserved so subsets stay bbox-sorted.','Subsets are explicitly sorted by Hilbert key.')
 # Use the same import convention as existing utils imports.
 import re
 m=re.search(r'^from (.*?utils)\.',s,re.M)
 prefix=m.group(1) if m else ('utils' if not name.startswith('utils/') else '.').rstrip('.')
 module=(prefix+'.' if prefix else '.')+'geoparquet_layout'
 tree=ast.parse(s); pos=0
 for node in tree.body:
  if isinstance(node,ast.Expr) and isinstance(node.value,ast.Constant) and isinstance(node.value.value,str): pos=node.end_lineno
  elif isinstance(node,ast.ImportFrom) and node.module=='__future__': pos=node.end_lineno
  else: break
 lines=s.splitlines(keepends=True); lines.insert(pos,f'from {module} import SPATIAL_ORDER, ROW_GROUP_SIZE\n'); s=''.join(lines)
 ast.parse(s); changes[path]=s
helper.write_text((Path(__file__).parent/'geoparquet_layout.py').read_text())
for path,s in changes.items(): path.write_text(s)
print('Applied. Review git diff and git status before committing.')
