"""Crop the KiCad layer SVGs to the board, make them recolourable, copy the schematic SVG into site/."""
import re, glob, os, shutil, subprocess
os.chdir(os.path.dirname(os.path.abspath(__file__)))
for f in glob.glob('site/layers/*.svg'):
    s = open(f).read()
    body = s[s.index('<g'):s.rindex('</svg>')]
    body = body.replace('#000000', 'currentColor').replace('#FFFFFF', 'var(--hole)')
    body = re.sub(r'<title>.*?</title>|<desc>.*?</desc>', '', body, flags=re.S)
    open(f, 'w').write(body)
subprocess.run(['kicad-cli', 'sch', 'export', 'svg', '-e', '-o', 'site/', '../kicad/jerk.kicad_sch'], check=True, capture_output=True)
os.replace('site/jerk.svg', 'site/schematic.svg')
print(sorted(os.listdir('site')), sorted(os.listdir('site/layers')))
