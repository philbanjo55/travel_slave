"""Yosemite Winter 2027 (trip 9aafecb8-0444-4b9e-89f6-13070c54f350, 3-7 Mar 2027): the place's constants, shared by the
Yosemite variants of the 3D terrain builders in this folder. The Teton / Faroes / Bethlehem builders are not changed:
these scripts import their functions and give them Yosemite's sources, boxes and ids ('yosemite', files 'yo*').
"""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); SUN3D = os.path.dirname(HERE)
sys.dont_write_bytecode = True
for p in (SUN3D, os.path.join(SUN3D, 'lidar'), os.path.join(SUN3D, 'teton_colour')):
    if p not in sys.path: sys.path.insert(0, p)

TRIP = '9aafecb8-0444-4b9e-89f6-13070c54f350'
REGION = 'yosemite'
# the wide file (build_trip_terrain.py build ... --region yosemite --prefix yo --wide-km 22): terrarium zoom 13 at 2048
WIDE = dict(north=37.97, south=37.5, west=-119.99, east=-119.23, n=2048, base=0.0, step=0.5, path='yosemite_z13.png')
WBOX = (WIDE['north'], WIDE['south'], WIDE['west'], WIDE['east'])
EPSG_UTM = 'EPSG:26911'   # UTM 11N (NAD83): the 3DEP 1 m DEM tiles here
UTM_ZONE = 11
# USGS 3DEP 1 m DEM projects (National Map staged products), best first. The 2019 Yosemite NP lidar covers the valley
# and the rims; the 2022 Sierra Nevada one the country round it. The lidar POINT CLOUD of the 2019 survey is only on
# rockyweb.usgs.gov (refused by this environment's proxy) and is not in the public Entwine EPT bucket.
DEM_PROJECTS = ['CA_YosemiteNP_2019_D19', 'CA_SierraNevada_B22']
DEM13 = 'n38w120'          # the 1/3 arc-second (~10 m) tile under the whole region
# published summit heights (NAVD88, USGS / NPS), the listed spot and the radius the top is looked for in (El Capitan's
# top is not a summit: the ground goes on rising north of it toward Eagle Peak, so only 120 m round the benchmark)
SUMMITS = [('Half Dome', 37.74602, -119.53312, 2694, 450), ('El Capitan', 37.73389, -119.63750, 2307, 120),
           ('Clouds Rest', 37.76772, -119.48961, 3025, 450), ('Sentinel Dome', 37.72306, -119.58450, 2476, 450)]
KZ = 111132.0
def KX(lat): return 111320 * math.cos(math.radians(lat))
FILES_URL = 'https://ohshrzlvvxyovcjmdajc.supabase.co/storage/v1/object/public/terrain/'
