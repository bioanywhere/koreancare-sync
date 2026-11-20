import sys
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
f=TTFont(sys.argv[1]); out=sys.argv[2]
gs=f.getGlyphSet(); cmap=f.getBestCmap(); upm=f['head'].unitsPerEm; hmtx=f['hmtx']
def outline(text, size, track):
    s=size/upm; x=0; d=[]; bp=BoundsPen(gs); 
    for ch in text:
        g=cmap[ord(ch)]; 
        pen=SVGPathPen(gs); tp=TransformPen(pen,(s,0,0,-s,x,0)); gs[g].draw(tp); d.append(pen.getCommands())
        tb=TransformPen(bp,(s,0,0,-s,x,0)); gs[g].draw(tb)
        x+=hmtx[g][0]*s+track*size
    return ' '.join(d), x-track*size, bp.bounds
def wordmark(ink,dot,size=100):
    d,w,(x0,y0,x1,y1)=outline('beauty planner',size,-0.03)
    r=0.13*size; cx=x1+0.09*size+r; cy=-r
    pad=0.06*size
    minx=x0-pad; miny=y0-pad; maxx=cx+r+pad; maxy=y1+pad
    vb=f'{minx:.1f} {miny:.1f} {maxx-minx:.1f} {maxy-miny:.1f}'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" role="img" aria-label="beauty planner"><path fill="{ink}" d="{d}"/><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{dot}"/></svg>\n',(maxx-minx)/(maxy-miny)
def icon(bg,ink,dot):
    size=34*16; d,w,(x0,y0,x1,y1)=outline('bp',size,-0.03)
    r=0.135*size; total=(x1-x0)+0.09*size+2*r
    S=1024; ox=(S-total)/2-x0; 
    h=(y1-y0); oy=S/2+h/2-y1  # vertically center glyph box
    cx=ox+x1+0.09*size+r; cy=oy-r
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {S} {S}" role="img" aria-label="beauty planner"><rect width="{S}" height="{S}" rx="{S*0.22:.0f}" fill="{bg}"/><g transform="translate({ox:.1f} {oy:.1f})"><path fill="{ink}" d="{d}"/></g><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{dot}"/></svg>\n'
files={
 'beauty-planner-logo-navy.svg':wordmark('#0E1A2B','#C5613F')[0],
 'beauty-planner-logo-white.svg':wordmark('#FFFFFF','#FF7A57')[0],
 'beauty-planner-icon.svg':icon('#0E1A2B','#FFFFFF','#FF7A57'),
}
for n,c in files.items(): open(out+'/'+n,'w').write(c)
print('ratio',round(wordmark('#000','#000')[1],3))
