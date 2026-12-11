# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Registered fetal gross dissection in millimetres, +X left, +Y cranial, +Z anterior."""
from math import cos, exp, hypot, pi, sin

STAGES = {
    28: (.75, .80, .080, .022, 0.00, -47, 26),
    34: (.88, .91, .110, .067, 0.45, -74, 32),
    40: (1., 1., .122, .100, 1.00, -95, 41),
}


def y_shapes(stations, factors, relief=None, count=40):
    xs,ys,zs=factors
    return [
        [(xs*(x+rx*cos(t)*(1 if relief is None else relief(y,t)))*.001,
          ys*y*.001,
          zs*(z+rz*sin(t)*(1 if relief is None else relief(y,t)))*.001)
         for t in (2*pi*k/count for k in range(count))]
        for y,x,z,rx,rz in stations
    ]


def shell_surface(stations, factors):
    # This is an exposed dorsal shell with a full opening on the ventral side.
    angles=[-.14-pi*k/32 for k in range(33)]
    stations=tuple(stations)
    rings=[]
    for i,(y,x,z,rx,rz) in enumerate(stations):
        loops=[]
        for inset,indices in [(0,angles),(min(4,rx*.38,rz*.38),angles[::-1])]:
            loops.extend((
                .001*factors[0]*(x+(rx-inset)*cos(t)),
                .001*factors[1]*y,
                .001*factors[2]*(z+(rz-inset)*sin(t))) for t in indices)
        rings.append(loops[::-1])
    return rings


def lung_shape(age, factors, inner):
    stage=STAGES[age][4]
    # Two opposed socket transitions into broad main bronchi and sampled terminal pouches.
    if inner:
        common=[(74,0,6,1.0,1.1),(71,0,6,3.4,3.0),(63,0,6,4.3,3.7),
                (53,0,6,4.6,4.0),(42,0,6,5.5,4.7),(35,0,6,7.5,5.6)]
        left=[(29,5.0,6,4.2,4.6),(21,11,6,5.6,5.0),(11,19,6,6.2,5.5),
              (3,24,6,7+1.7*stage,6.4),(0,25,6,7+2.1*stage,6.2),
              (-3,25,6,6+1.0*stage,4.8),(-6,24,6,2.6,2.9)]
        right=[(29,-5.0,6,4.4),(21,-12,6,5.7),(11,-20,6,6.8),
               (4,-25,6,7.1+1.7*stage),(0,-26,6,7.4+2.1*stage),
               (-4,-26,6,6.8+1.0*stage),(-8,-25,6,2.4)]
    else:
        common=[(78,0,6,1.2,1.3),(74,0,6,6.6,6.0),(63,0,6,7.7,7.4),
                (53,0,6,8.4,8.2),(43,0,6,11.9,11.0),(35,0,6,16,13),(30,0,6,20,14),(24,0,6,25,16)]
        left=[(19,15,6,12.8,13.3),(15,19,6,14.6,14.1),(11,22,6,15.5,15.5),
              (3,25,6,16,15.5),(0,26,6,17,16),
              (-10,26,6,15.7,14.4),(-18,26,6,9.7,9),(-21,26,6,3.5,3.5)]
        right=[(19,-15,6,13.3),(15,-19,6,14.6),(11,-23,6,15.6),
               (4,-26,6,14.4),(0,-27,6,17.1),(-10,-27,6,16.7),
               (-20,-26,6,10.0),(-24,-26,6,3.0)]
    # The implementation of the welded junction uses right-handed axial traversals.
    def relief(y,t):
        term=exp(-((y+.5)/6)**4)
        if inner:
            return 1+stage*.12*term*cos(5*t+.32*y)+max(0,age-32)*.014*term*cos(9*t+.61*y)
        return 1-.095*exp(-((y-9-5*cos(t))/2.5)**2)
    rings=y_shapes(common+left,factors,relief,count=48)
    sx,sy,sz=factors
    fork=[(x*sx,y*sy,z*sz,r*sx,max(0,age-32)*.014*exp(-((y+.5)/6)**4)) if inner else (x*sx,y*sy,z*sz,r*sx) for y,x,z,r in right]
    return rings,[(len(common)-1,False,fork)]


def dimensions(age):
    size,head,primary,secondary,chamber,testis,limb=STAGES[age]
    body_factors=(size,size,size)
    cranial_factors=(head,size,head)
    silhouette=[
        (-111,0,-12,4,5),(-103,0,-13,30,21),(-87,0,-12,46,34),
        (-62,0,-6,49,35),(-35,0,2,49,40),(-11,0,4,49,35),
        (14,0,3,53,35),(34,0,5,54,31),(53,0,5,49,26),
        (64,0,2,32,17),(76,0,-2,25,24),(87,0,0,33,33),
        (97,0,3,43,47),(111,0,5,55,57),(130,0,5,65,66),
        (153,0,3,68,65),(176,0,-1,61,57),(195,0,0,38,35),
        (205,0,3,13,13),(208,0,3,2,2),
    ]
    silhouette=[
        (y,x,z*(1+(head/size-1)*max(0,min(1,(y-66)/31))),
         rx*(1+(head/size-1)*max(0,min(1,(y-66)/31))),
         rz*(1+(head/size-1)*max(0,min(1,(y-66)/31))))
        for y,x,z,rx,rz in silhouette
    ]
    tissue={
        "dorsal_envelope": shell_surface(silhouette,body_factors),
        "external_craniosomatic_contour": y_shapes(silhouette,body_factors),
    }
    for side, label in [(-1,"right"),(1,"left")]:
        def fold(y,t):
            ramp=exp(-((y-149)/39)**4)
            return 1+ramp*(primary*cos(5*t+.105*(y-151)+.17*sin(3*t))+
                secondary*cos(9*t-.125*(y-151)+.52*sin(t))+max(0,age-29)*.0019*cos(15*t+.15*(y-163)))
        cortex=[
          (127,side*24,19,3,6),(132,side*25,16,14,19),(139,side*26,9,18,29),
          (146,side*26,5,20,36),(158,side*26,3,20,37),(172,side*25,3,19,32),
          (183,side*21,3,16,24),(192,side*17,3,10,14),(198,side*12,3,2,3),
        ]
        tissue[label+"_cerebrum"]=y_shapes(cortex,cranial_factors,fold,64)
        x=side*(22 if age==28 else 16 if age==34 else 12)
        z=-20 if age==28 else 9 if age==34 else 17
        tissue[label+"_testis"]=y_shapes([(testis-4.5,x,z,1,1),(testis-2,x,z,4.0,3.3),
            (testis+2,x,z,4.1,3.4),(testis+5,x,z,1,1)],body_factors,count=24)
        # Folded humero-ulnar and thigh-leg silhouettes. The dissection retains texture-free skins.
        tissue[label+"_flexed_arm"]=y_shapes([
            (-9,side*35,46+.22*(limb-41),2,2),(2,side*42,48+.22*(limb-41),10,9),(14,side*48,47+.17*(limb-41),12,10),
            (30,side*52,39,11,10),(47,side*47,29,8,8),(57,side*39,26,2,2)],
            body_factors,count=32)
        tissue[label+"_flexed_leg"]=y_shapes([
            (-89,side*32,34,3,3),(-78,side*40,34,13,12),(-64,side*43,40,15,14),
            (-52,side*39,49+.24*(limb-41),14,13),(-41,side*32,52+.24*(limb-41),11,11),(-29,side*26,48+.24*(limb-41),9,9),
            (-20,side*22,42,6,6),(-15,side*21,39,2,2)],body_factors,count=32)
    def fossa_relief(y,t):
        # Shallow vermian lamina relief concentrated on the posterior cerebellar face.
        return 1+(0.026+0.030*chamber)*exp(-((y-111)/12)**4)*max(0,-sin(t))*cos(.85*y+2*t)
    tissue["posterior_fossa_solid"]=y_shapes([
        (80,0,3,3,3),(86,0,0,11,12),(92,0,-3,16,17),(97,0,-5,21,19),
        (101,0,-8,24,20),(105,0,-8,28,21),(110,0,-7,29,22),
        (115,0,-7,26,20),(120,0,-8,22,18),(124,0,-9,15,14),(129,0,-10,4,5)],
        cranial_factors,fossa_relief,48)
    tissue["cisternal_cutter"]=y_shapes([
        (87,0,-3,1.5,1.7),(89,0,-5,5.1,4.0),(93,0,-8,8,5.3),
        (97,0,-8,7,4.7),(100,0,-5,3.7,3.0),(104,0,-4,4.0,2.9),
        (108,0,-3,9+chamber,5.3),(112,0,-2,10+chamber,5.9),(116,0,-1,6.9,4.3),
        (120,0,0,3.6,2.8),(122,0,0,2,1.7)],
        cranial_factors,count=40)
    # Distal sigmoid and rectal sample. Material occupancy is retained within the cutter.
    colon=[
        (-96,0,-2,4,4),(-92,0,-2,10,9),(-87,0,-2,12,10),(-78,0,-2,13,10),
        (-69,1,0,16,11),(-61,6,5,17,12),(-53,11,6,19,14),
        (-45,13,5,18,13),(-36,9,4,13,12),(-32,7,3,12,11),(-27,6,3,7,7),(-24,6,3,2,2),
    ]
    meconium=[
        (-82,0,-1,1.5,1.5),(-79,0,-1,3,3),(-72,1,0,4.3,3.7),(-65,3,2,5.0,4.1),
        (-58,7,5,6,4.5),(-51,10,6,6.8,4.8),(-45,11,5,4.4,3.8),(-41,10,4,1.5,1.5),
    ]
    tissue["colon_solid"]=y_shapes(colon,body_factors)
    tissue["intestinal_cutter"]=y_shapes([(-89,0,-2,2,2)]+[(y,x,z,.64*rx,.65*rz) for y,x,z,rx,rz in colon[2:-2]]+[(-30,6,3,2,2)],
        body_factors)
    tissue["meconium"]=y_shapes(meconium,body_factors,count=32)
    lung_mantle=lung_shape(age,body_factors,False)
    airway=lung_shape(age,body_factors,True)
    return tissue,lung_mantle,airway

