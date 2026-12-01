"""Reuse the Q1 pair-sheet convention, actual640/240 labels, fail on missing image."""
from pathlib import Path
from PIL import Image, ImageDraw

root=Path(r'C:\Users\bagma\dv-v1\out\Q1S-SOL\pr118')
out=root/'sheets'; out.mkdir(exist_ok=True)
for engine in ('matplotlib','plotly','vega','echarts','antv'):
    rows=[]
    for theme in ('light','dark'):
        for size,width in (('spec',640),('narrow',240)):
            tiles=[]
            for side in ('base','head'):
                im=Image.open(root/side/'shots'/f'{engine}-stat-{theme}-{size}.png').convert('RGB')
                tile=Image.new('RGB',(im.width,im.height+24),'#dddddd')
                tile.paste(im,(0,24))
                label=('BASE table control' if side=='base' else 'HEAD stat fallback')+f' {engine} {theme} {width}px'
                ImageDraw.Draw(tile).text((4,4),label,fill='black'); tiles.append(tile)
            row=Image.new('RGB',(sum(t.width for t in tiles)+8,max(t.height for t in tiles)),'#888888')
            row.paste(tiles[0],(0,0)); row.paste(tiles[1],(tiles[0].width+8,0)); rows.append(row)
    sheet=Image.new('RGB',(max(r.width for r in rows),sum(r.height for r in rows)+8*(len(rows)-1)),'#888888')
    y=0
    for row in rows:sheet.paste(row,(0,y)); y+=row.height+8
    sheet.save(out/f'{engine}.png',optimize=True)
    print(engine,sheet.size)
