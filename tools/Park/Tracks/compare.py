"""Compare one verified three-band section. No scenario depth is implicit."""
from math import isfinite
from tracks import REV, RINGS, heights, wheel


def compare(section, *, depth_m, width_m):
    if not section["trial_eligible"] or not isfinite(depth_m) or depth_m < 0:
        raise ValueError("Use a verified three-band section and a finite nonnegative test depth")
    edges = section["edges_m"]
    left, right = section["profile"][0][0], section["profile"][-1][0]
    knots = sorted({*(row[0] for row in section["profile"]), *edges,
                    *(left+(right-left)*i/400 for i in range(1,400))})
    result = dict(revision=REV, station_m=section["station_m"], observed_depth_m=None,
                  illustrative_depth_m=depth_m, independent_flat_tread_width_m=width_m,
                  model="Static transverse support. Independent rigid treads. No axle or dynamics.",
                  columns=["offset_m", "visible_y", "collision_y"])
    for key, depth in (("baseline",0.), ("trial",depth_m)):
        result[key] = dict(
            wheels={name:wheel(section,i,depth_m=depth,width_m=width_m) for i,name in enumerate(RINGS)},
            section=[[x,*heights(section,x,depth_m=depth)] for x in knots])
    result["contact_drop_m"] = {name: result["baseline"]["wheels"][name]["contact_y_m"] -
                                     result["trial"]["wheels"][name]["contact_y_m"] for name in RINGS}
    return result


def draw(data, section):
    """Use one scale for both coordinates and panels. Tyre icon is a 0.60 m flat-bottom section."""
    panels = data["baseline"], data["trial"]
    a,b,c,d = section["edges_m"]
    x0, x1 = (section["profile"][i][0] for i in (0,-1))
    ymin = min(p[2] for panel in panels for p in panel["section"])
    ymax = max(w["contact_y_m"] for panel in panels for w in panel["wheels"].values())+.60
    k = min(660/(x1-x0), 198/(ymax-ymin))
    text = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1520 570" width="1520" height="570" lang="ru">',
            '<title>ГПКиО · видимый грунт и опора колёс</title>',
            '<style>text{font-family:Segoe UI,Arial,sans-serif;fill:#172f3b}</style>',
            '<rect width="1520" height="570" fill="#f1f4f5"/>']
    add = text.append
    def label(x,y,s,size=17,bold=False,centre=False):
        add(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{600 if bold else 400}" '
            f'text-anchor="{"middle" if centre else "start"}">{s}</text>')
    def fmt(x,n=1):
        return f"{x:.{n}f}".replace(".",",")
    depth = fmt(data["illustrative_depth_m"]*1000)
    width = data["independent_flat_tread_width_m"]
    label(36,49,"ГПКиО   /   Две полосы открытого грунта",32,True)
    label(36,83,f'Q17   ·   Сечение в {data["station_m"]} м от начала расчётной оси   ·   Масштаб по обеим осям одинаковый   ·   Глубина на месте неизвестна',19)
    for i, panel in enumerate(panels):
        off = 32+736*i
        def X(t): return off+360+(t-(x0+x1)*.5)*k
        def Y(y): return 376-(y-ymin)*k
        add(f'<rect x="{off}" y="110" width="720" height="352" rx="14" fill="white"/>')
        label(off+30,151,["Поверхность карты",f"Опыт с углублением на {depth} мм"][i],24,True)
        for lo,hi,name in ((a,b,"Внешняя"), (b,c,"Трава"), (c,d,"Внутренняя")):
            label(X((lo+hi)/2),198,name,16,True,True)
        def path(j, rows):
            return " ".join(f"{X(p[0]):.3f},{Y(p[j]):.3f}" for p in rows)
        for lo,hi,colour in ((x0,a,"#c2d9c2"),(a,b,"#e0c7a5"),(b,c,"#abcfac"),(c,d,"#e0c7a5"),(d,x1,"#c2d9c2")):
            rows = [p for p in panel["section"] if lo <= p[0] <= hi]
            add(f'<polygon points="{X(lo)},395 {path(1,rows)} {X(hi)},395" fill="{colour}"/>')
        if i:
            add(f'<polyline points="{path(2,panels[0]["section"])}" fill="none" stroke="#929ca0" stroke-dasharray="5 4" stroke-width="1.6"/>')
        for j, colour, thick in ((1,"#825632",3.7),(2,"#0b6968",1.8)):
            add(f'<polyline points="{path(j,panel["section"])}" fill="none" stroke="{colour}" stroke-width="{thick}"/>')
        for name in RINGS:
            w = panel["wheels"][name]
            x,y = X(w["axis_offset_m"]),Y(w["contact_y_m"])
            add(f'<rect x="{x-width*k/2}" y="{y-.6*k}" width="{width*k}" height="{.6*k}" fill="#254759"/>')
            for f in (-.25,.25):
                add(f'<path d="M{x+f*width*k},{y-.6*k+2}V{y-2}" stroke="#658898" stroke-width="1.5"/>')
            add(f'<circle cx="{X(w["contact_offset_m"])}" cy="{y}" r="3.5" fill="#cf4f23" stroke="white"/>')
        label(off+30,433,["Высота контакта, м","Снижение опоры, мм"][i],17,True)
        vals = [fmt(data["contact_drop_m"][n]*1000) if i else fmt(panel["wheels"][n]["contact_y_m"],3) for n in RINGS]
        label(off+290,433,f'Внешняя   {vals[0]}       Внутренняя   {vals[1]}',17)
    label(36,501,f"Условные колёса независимы. Ширина плоского протектора {fmt(width*1000,0)} мм. Точка отмечает контакт с коллайдером. Пунктир показывает исходный профиль.",17)
    label(36,536,"Контуры поверхности и коллайдера совпадают в масштабе схемы. Контуры грунта датированы 20.09.2024. Расчёт по файлам карты f82f279.",17)
    return "\n".join(text+["</svg>"])
