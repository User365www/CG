EPS = 1e-9
INSIDE, LEFT, RIGHT, BOTTOM, TOP = 0, 1, 2, 4, 8

def _outcode(x, y, xmin, ymin, xmax, ymax):
    code = INSIDE
    if x < xmin: code |= LEFT
    elif x > xmax: code |= RIGHT
    if y < ymin: code |= BOTTOM
    elif y > ymax: code |= TOP
    return code

def cohen_sutherland(x1, y1, x2, y2, xmin, ymin, xmax, ymax):
    """Сазерленд—Коэн. Пересечения вычисляются из явного уравнения прямой."""
    if xmin >= xmax or ymin >= ymax:
        raise ValueError("Требуется xmin < xmax и ymin < ymax.")
    dx, dy = x2-x1, y2-y1
    vertical = abs(dx) < EPS
    if not vertical:
        k = dy / dx
        b = y1 - k*x1

    c1 = _outcode(x1,y1,xmin,ymin,xmax,ymax)
    c2 = _outcode(x2,y2,xmin,ymin,xmax,ymax)
    while True:
        if not (c1 | c2):
            return [(x1,y1),(x2,y2)]
        if c1 & c2:
            return None
        code = c1 if c1 else c2

        if code & TOP:
            y = ymax
            if vertical:
                x = x1
            elif abs(k) < EPS:
                return None
            else:
                x = (y-b)/k
        elif code & BOTTOM:
            y = ymin
            if vertical:
                x = x1
            elif abs(k) < EPS:
                return None
            else:
                x = (y-b)/k
        elif code & RIGHT:
            x = xmax
            y = k*x+b if not vertical else y1
        else:  # LEFT
            x = xmin
            y = k*x+b if not vertical else y1

        if code == c1:
            x1,y1=x,y
            c1=_outcode(x1,y1,xmin,ymin,xmax,ymax)
        else:
            x2,y2=x,y
            c2=_outcode(x2,y2,xmin,ymin,xmax,ymax)

def _cross(ax,ay,bx,by):
    return ax*by-ay*bx

def validate_convex_polygon(poly):
    if len(poly)<3:
        raise ValueError("Нужно минимум 3 вершины.")
    if len(set((float(x),float(y)) for x,y in poly)) != len(poly):
        raise ValueError("Вершины не должны повторяться.")
    area2=sum(poly[i][0]*poly[(i+1)%len(poly)][1] -
              poly[(i+1)%len(poly)][0]*poly[i][1] for i in range(len(poly)))
    if abs(area2)<EPS:
        raise ValueError("Площадь многоугольника должна быть ненулевой.")
    orientation=1 if area2>0 else -1
    signs=[]
    for i in range(len(poly)):
        a,b,c=poly[i],poly[(i+1)%len(poly)],poly[(i+2)%len(poly)]
        turn=_cross(b[0]-a[0],b[1]-a[1],c[0]-b[0],c[1]-b[1])
        if abs(turn)>EPS: signs.append(1 if turn>0 else -1)
    if not signs or any(s!=signs[0] for s in signs):
        raise ValueError("Многоугольник должен быть выпуклым, вершины задаются по порядку.")
    return orientation

def cyrus_beck(p0,p1,polygon):
    """Отсечение отрезка выпуклым многоугольником (Кирус—Бек)."""
    orientation=validate_convex_polygon(polygon)
    dx,dy=p1[0]-p0[0],p1[1]-p0[1]
    t_enter,t_leave=0.0,1.0
    for i,a in enumerate(polygon):
        b=polygon[(i+1)%len(polygon)]
        ex,ey=b[0]-a[0],b[1]-a[1]
        f0=orientation*_cross(ex,ey,p0[0]-a[0],p0[1]-a[1])
        fd=orientation*_cross(ex,ey,dx,dy)
        if abs(fd)<EPS:
            if f0 < -EPS: return None
            continue
        t=-f0/fd
        if fd>0: t_enter=max(t_enter,t)
        else: t_leave=min(t_leave,t)
        if t_enter-t_leave>EPS: return None
    if t_enter>1+EPS or t_leave<-EPS: return None
    return [(p0[0]+t_enter*dx,p0[1]+t_enter*dy),
            (p0[0]+t_leave*dx,p0[1]+t_leave*dy)]

def clip_segments(segments,mode,window=None,polygon=None):
    result=[]
    for s in segments:
        if mode=="rectangle": result.append(cohen_sutherland(*s,*window))
        elif mode=="polygon": result.append(cyrus_beck(s[:2],s[2:],polygon))
        else: raise ValueError("Неизвестный режим отсечения.")
    return result
