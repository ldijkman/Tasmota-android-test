#!/usr/bin/env python3
# Copies the house-server pieces from pc/scan-control.py into the Android app (assets/house/),
# so the phone house server (HouseServer.java) serves the same bridge, PIN page and web-app files as the PC.
# Run after every change of BRIDGE_JS / PIN_PAGE / MANIFEST / SW_JS in pc/scan-control.py.
import ast, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(ROOT, 'pc', 'scan-control.py'), encoding='utf-8').read()
tree = ast.parse(src)
vals = {}
for node in tree.body:
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
        n = node.targets[0].id
        if n in ('BRIDGE_JS', 'PIN_PAGE', 'SW_JS'):
            vals[n] = ast.literal_eval(node.value)
        elif n == 'MANIFEST':
            vals[n] = eval(compile(ast.Expression(node.value.args[0]), 'manifest', 'eval'))   # a dict with a list comprehension
out = os.path.join(ROOT, 'plafond-led-app', 'app', 'src', 'main', 'assets', 'house')
os.makedirs(out, exist_ok=True)
import json
open(os.path.join(out, 'pc-bridge.js'), 'w', encoding='utf-8').write(vals['BRIDGE_JS'])
open(os.path.join(out, 'pin.html'), 'w', encoding='utf-8').write(vals['PIN_PAGE'].replace('(the PC that runs it)', '(the phone or PC that runs it)'))
open(os.path.join(out, 'sw.js'), 'w', encoding='utf-8').write(vals['SW_JS'])
open(os.path.join(out, 'manifest.json'), 'w', encoding='utf-8').write(json.dumps(vals['MANIFEST']))
print('ok:', ', '.join(sorted(os.listdir(out))))
