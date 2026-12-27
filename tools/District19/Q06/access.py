"""Probe 60A entrance, lanes, walls and roof in world coordinates."""
import numpy as np
import shapely as sh

def verify_access(visual,solid,legacy_solid,context,result,item,camera,landing,
                  east,north,up,world,grade,hulls,hit):
    clearance = np.concatenate((solid,context))

    rays = {}
    def check_ray(name,start,ray,length,blocked):
        distance = hit(solid,start,ray,length)
        assert (distance is not None)==blocked, (name,distance)
        assert hit(context,start,ray,length,False) is None, name
        if not blocked:
            assert hit(solid,start,ray,length,False) is None
        rays[name] = dict(start=start,direction=ray,length=length,solid_m=distance)
        return rays[name]

    for i,x in enumerate((-4.,-3.6,-3.2)):
        for h in (.85,1.41,2.04):
            check_ray(f'clear{i}-{h}',world(x,11.26,h),-north,3.11,False)
            door = check_ray(f'closed{i}-{h}',world(x,8.31,h),-north,.66,True)
            door['visual_m'] = hit(visual,door['start'],-north,.66)
            assert door['visual_m'] is not None and abs(door['solid_m']-.364)<1e-5
    for label,x,y,z in [('pole',10.91,-16.241,1),('A01',5.33,10.11,.9),('A02',-.525,12.059,.82),
                        ('A03',-8.74,10.583,.82),('A04',-11.771,3.696,1)]:
        check_ray(label,world(x+.745,y,z),-east,1.42,True)
    roof = check_ray('roof',world(0,0,14),-up,16,True)
    roof['previous_solid_m'] = hit(legacy_solid,roof['start'],-up,16)
    roof['visual_m'] = hit(visual,roof['start'],-up,16)
    assert roof['visual_m'] and roof['previous_solid_m']
    for face,axis in zip(('east','west','north','south'),(east,-east,north,-north)):
        wall = check_ray(face,world(0,0,3)+axis*12,-axis,6,True)
        wall['visual_m'] = hit(visual,wall['start'],-axis,6)
        assert wall['visual_m'] is not None
    result['rays'] = rays
    result['stairs'] = []
    for x in (-4.,-3.602,-3.202):
        track = []
        for n in range(7):
            start = world(x,7.946+1.52-.145+.29*n,.82)
            contact = hit(clearance,start,-up,2)
            y = start[1]-contact if contact is not None else grade(start[[0,2]])
            assert (contact is None)==(n==6)
            track.append([start[0],y,start[2]])
        rise = -np.diff(np.array(track)[:,1])
        assert 0<rise.min()<=rise.max()<.161
        result['stairs'].append(dict(surface_xyz=track,max_rise_m=rise.max()))

    # Original Model16 control lines. Check full segments against projected solids, including trunks.
    lines = {
        'southern_lane':[(-31,-6.78),(-27,-10.12),(-21.3,-12.793),(-10,-13.196),(-2.27,-13.339),
                         (4.641,-13.093),(9.93,-12.806),(12.96,-12.089)],
        'west_track':[(-21,-12.73),(-18.65,-10.981),(-16.055,-7.11),(-14.986,-2.27),
                      (-14.519,8.454),(-15.18,16.27),(-16.44,19.463)],
        'north_footpath':[(-3.602,10.606),(-3.69,12.256),(-4.39,14.496),(-4.15,17.78),(-3.51,19.89)]}
    result['tracks'] = {}
    obstacles = hulls(clearance)
    for name,points in lines.items():
        path = [world(x,y)[[0,2]] for x,y in points]
        line = sh.LineString(path)
        gap = sh.distance(obstacles,line).min()
        contacts = np.flatnonzero(sh.intersects(obstacles,line))
        entry = dict(walk_xyz=[[x,grade([x,z]),z] for x,z in path],solid_gap_m=gap)
        if name=='north_footpath':
            assert len(contacts) and np.all((contacts>=landing.start)&(contacts<landing.stop))
            covered = sh.union_all(sh.intersection(obstacles[contacts],line))
            entry.update(landing_contact_m=covered.length,solid_triangle_ids=contacts)
            assert .310<covered.length<.311 and covered.distance(sh.Point(path[0]))<1e-7
            assert sh.distance(obstacles[landing.stop:],line).min()>.65
        else:
            assert not len(contacts) and gap>1.49
        result['tracks'][name] = entry

    direction = np.array(item['target'])-camera
    length = np.linalg.norm(direction)
    direction /= length
    assert hit(context,camera,direction,length,False) is None
    result['front_ray'] = dict(direction=direction,length=length,visual_m=hit(visual,camera,direction,length),
                               solid_m=hit(solid,camera,direction,length),retained_m=None)
