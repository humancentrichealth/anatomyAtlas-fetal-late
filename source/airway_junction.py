# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
from math import atan2,cos,hypot,pi,sin
MM=.001

def split_ring(ring):
    """Divide a parent ring into oriented daughter sockets sharing a diameter."""
    i, j = len(ring)//4, 3*len(ring)//4
    a, b = ring[i], ring[j]
    seam = [[(1-f)*x + f*y for x,y in zip(a,b)]
            for f in (k/24 for k in range(1,24))]
    return ring[i:j+1] + seam[::-1], ring[j:] + ring[:i+1] + seam


def centre(ring):
    return tuple(sum(p[i] for p in ring)/len(ring) for i in range(3))


def normal_basis(first, second):
    dy, dz = second[1]-first[1], second[2]-first[2]
    length = hypot(dy,dz)
    return dz/length, -dy/length


def angles(ring, basis):
    mid = centre(ring)
    return [atan2((p[1]-mid[1])*basis[0] + (p[2]-mid[2])*basis[1], p[0]-mid[0]) for p in ring]


def rounded(point, theta, basis, radius_mm):
    ry, rz = basis
    radius = radius_mm * MM
    return [point[0] + radius*cos(theta), point[1] + radius*sin(theta)*ry, point[2] + radius*sin(theta)*rz]


def redistribute(ring, theta, basis):
    """Re-sample an existing circle at the asymmetric angles of the weld socket."""
    mid = centre(ring)
    angle_samples = angles(ring, basis)
    ordered = sorted(zip(angle_samples, ring))
    expanded = [(ordered[-1][0]-2*pi,ordered[-1][1]),*ordered,(ordered[0][0]+2*pi,ordered[0][1])]
    result=[]
    for raw in theta:
        sample=atan2(sin(raw),cos(raw))
        for (lo,p),(hi,q) in zip(expanded, expanded[1:]):
            if lo <= sample <= hi:
                fraction = (sample-lo)/(hi-lo)
                result.append([(1-fraction)*x+fraction*y for x,y in zip(p,q)])
                break
    return result


def ring_cap(ring, first):
    pole = [centre(ring)] * len(ring)
    return [pole,ring] if first else [ring,pole]


def branches(rings, forks):
    """Generate native loft patches for a capped, branched cutter."""
    parts=[]
    active=rings
    parts.append((ring_cap(active[0],True),1))
    for index, positive, spur in forks:
        start = max((prior for prior,_,_ in forks if prior<index), default=0)
        parts.append((active[start:index+1],2))
        fork_ring=active[index]
        phase = max(range(len(fork_ring)), key=lambda j: fork_ring[j][0])
        aligned = fork_ring[phase:] + fork_ring[:phase]
        negative_ring, positive_ring = split_ring(aligned)
        branch_slot, main_slot = (positive_ring,negative_ring) if positive else (negative_ring,positive_ring)
        flow = normal_basis(centre(active[index-1]),centre(active[index+1]))
        branch_theta = angles(branch_slot,flow)
        spur_rings = [branch_slot]
        for x,y,z,radius,*tip in spur:
            amplitude=tip[0] if tip else 0
            spur_rings.append([rounded((x*MM,y*MM,z*MM),theta,flow,radius*(1+amplitude*cos(8*theta+.48*y))) for theta in branch_theta])
        parts.extend(((spur_rings,2),(ring_cap(spur_rings[-1],False),1)))
        main_theta = angles(main_slot,flow)
        next_rings = [main_slot]
        for following in range(index+1,len(active)):
            basis=normal_basis(centre(active[following-1]),centre(active[min(following+1,len(active)-1)]))
            # Ease from the seam's angular density to uniform points before the next junction.
            uniform = [main_theta[0] + j*2*pi/len(main_theta) for j in range(len(main_theta))]
            factor = min(1,(following-index)/3)
            phase = [theta + factor*atan2(sin(u-theta),cos(u-theta)) for theta,u in zip(main_theta,uniform)]
            next_rings.append(redistribute(active[following],phase,basis))
        active = [None]*index + next_rings
    last = forks[-1][0]
    parts.extend(((active[last:],2),(ring_cap(active[-1],False),1)))
    return parts


