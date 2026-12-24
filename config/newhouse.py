"""Plan of KRZ1156, metres. Segments run from left to right as seen from outside."""
from math import dist

def walls(model, dimensions):
    w,d = dimensions['width'], dimensions['depth']
    g = model['geometry']
    a,b,c,e = w-g['garageWidth'],g['porchDepth'],g['patioWidth'],g['loungeDepth']
    return {
        'entry': ((0,b),(a,b)), 'return': ((a,b),(a,0)),
        'gate': ((a,0),(w,0)), 'garage': ((w,0),(w,g['garageDepth'])),
        'side': ((w,g['garageDepth']),(w,d)), 'rear': ((w,d),(c,d)),
        'suite': ((c,d),(c,e)), 'patio': ((c,e),(0,e)),
        'left': ((0,e),(0,b))
    }


def check(model,config):
    segments=walls(model,config['dimensions'])
    g=model['geometry']
    spans={}
    for key,o in config['openings'].items():
        wall=o['wall']
        length=dist(*segments[wall])
        lo,hi=g['clearance'][wall]
        l,r=o['offset']-o['width']/2,o['offset']+o['width']/2
        if l<lo-1e-8 or r>length-hi+1e-8:
            raise ValueError(f'{key}: za blisko narożnika lub słupa')
        if o['sill']+o['height']>g['groundCeilingZ']+1e-8:
            raise ValueError(f'{key}: przekroczona wysokość parteru')
        for other,left,right in spans.setdefault(wall,[]):
            if min(right-l,r-left)>-g['openingGap']+1e-8:
                raise ValueError(f'{key}, {other}: kolizja lub za mały odstęp')
        spans[wall].append((key,l,r))
