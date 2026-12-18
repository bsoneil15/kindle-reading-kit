"""Build the Editorial Soft review EPUB, contact sheet and six chart assets locally."""
from pathlib import Path
import argparse, html, os, sys
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import kindle_epub as ep
import kindle_charts as kit
from epub_nav import build_nav
from render_charts import build, DATA, SOURCE

def main(out):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
    ep.notes_reset()
    charts=build(out/'charts')
    title='E-ink Chart Default: Editorial Soft'
    meta=dict(title=title,date='2026-11-06',
              desc='Six chart forms with bold black emphasis and soft gray context; all data fictional.')
    ep.CSS+='\n.compact h1 {margin-bottom:0.4em;} .compact .short {margin-bottom:0.65em;}\n'
    escape=html.escape
    ep.make_cover(str(out/'cover.jpg'),'PAPERWHITE DESIGN REVIEW',['Editorial','Soft'],
                  '6 chart forms. 1 bold black focal series. Thin gray context.','FICTIONAL DATA')
    by_file={Path(c['path']).stem:c for c in charts}
    def menu_label(form, chart):
        return '%s: %s' % (form, chart['title'].rstrip('.'))
    chapters=[
        ('Change over time','North pulls away over 12 months.',
         ['4 views show the same 12 months.','North is the black series in each.','South gains only 4.'],
         [('line','Line'),('slope','Slope'),('sparkline-table','Sparkline table'),('small-multiples','Small multiples')]),
        ('Size and spread','North leads December and spans the widest range.',
         ['North ends the year at 96.','South ends at 40.','Ranges are observed minima and maxima.'],
         [('ranked-bar','Ranked bar'),('range','Observed range')]),
    ]
    order=['cover','start','contents']
    for _label,_t,_s,secs in chapters:
        order+=[f for f,_ in secs]
    order+=['data','feedback']
    titles={}
    for _label,_t,_s,secs in chapters:
        for f,form in secs:
            titles[f]=menu_label(form, by_file[f])
    titles.update(cover='Cover',start='How this edition works',contents='Contents',data='Data in text',feedback='Feedback')
    src_note='<p class="small">'+escape(SOURCE)+'</p>'
    def nxt(name):
        i=order.index(name); n=order[i+1] if i+1<len(order) else 'contents'
        return ep.next_link(n+'.xhtml',titles[n])
    bodies={}
    bodies['cover']=('', 'cover')
    start=ep.chapter_head('How this edition works','1 black series carries the story.',[
        '6 chart forms use the same fictional data.',
        '3 regions share one highlighted series: North.',
        'One style preset ships in this sample.'])
    start+='<p class="lede">Read without zooming. Compare the hierarchy, not just the chart form.</p>'
    start+='<p><b>Fast path:</b> <a href="line.xhtml">line</a>, <a href="ranked-bar.xhtml">ranked bar</a>, then <a href="feedback.xhtml">3 questions</a>.</p>'
    start+='<p class="small">Target: 6.8-inch Paperwhite, 300 ppi, portrait. Preview is simulated, not verified on hardware. Page count varies with settings.</p>'
    bodies['start']=('<div class="compact">'+start+nxt('start')+src_note+'</div>','chapter')
    images=[]
    for label,claim,short,secs in chapters:
        sec_links=[(f+'.xhtml',menu_label(form, by_file[f])) for f,form in secs]
        for i,(f,form) in enumerate(secs):
            c=by_file[f]; src='img/'+Path(c['path']).name
            images.append((c['path'],src))
            fig=kit.figure_html(c,alt=kit.chart_alt(c),fallback=True)
            head=ep.section_head(menu_label(form, c), hid=f)
            if i==0:
                body=ep.chapter_head(label,claim,short,sec_links)+head+fig
                bodies[f]=('<div class="compact">'+body+'</div>','chapter')
            else:
                body=head+fig
                bodies[f]=('<div class="chart-page">'+body+'</div>','section')
    import kindle_tables as kt
    data=ep.chapter_head('Data in text','3 regions repeat the same 12 months.',[
        'North rises from 52 to 96 thousand shipments.',
        'Central rises from 48 to 64 thousand shipments.',
        'South rises from 36 to 40 thousand shipments.'],
        [('jan-dec','January and December'),('all-months','All 12 months')])
    data+='<p class="lede">The full fictional input is retained for checking every form.</p>'
    data+='<p class="small">Months: '+', '.join(DATA['months'])+'. Units: thousand shipments, 2025.</p>'
    rows=[{'Region':k,'Jan':v[0],'Dec':v[-1]} for k,v in DATA['series'].items()]
    data+='<h2 id="jan-dec">January and December</h2><p class="small kt-lead">Thousand shipments.</p>'
    data+=kt.text_table_html(['Region','Jan','Dec'],rows,focal='North',sort_by='Dec')
    data+='<h2 id="all-months">All 12 months</h2>'
    data+='<p class="small kt-lead">Each list is one region, January through December, in order.</p>'
    for region,values in DATA['series'].items():
        data+=('<div class="rec"><p class="rec-h">'+escape(region)+'</p>'
               '<ol aria-label="'+escape(region)+', monthly shipments in thousands, 2025">'
               +''.join('<li><span class="k">'+escape(m)+'</span>: '+str(v)+'</li>'
                        for m,v in zip(DATA['months'], values))
               +'</ol></div>')
    data+=nxt('data')+'<p class="small">Ranges show observed monthly minima and maxima, not uncertainty intervals.</p>'
    bodies['data']=('<div class="compact">'+data+'</div>','chapter')
    feedback=ep.chapter_head('Feedback','3 answers will refine the default.',[
        '1 bold black series stays in every option.',
        '5 alternative styles remain available in the style module.',
        '0 files have been published by this build.'])
    feedback+='<ol><li><b>Emphasis:</b> Does the black North series stand out enough without feeling heavy?</li>'
    feedback+='<li><b>Softness:</b> Are gray context and light guides visible at normal size, or too faint?</li>'
    feedback+='<li><b>Forms:</b> Which of the 6 chart types feels most useful, and which needs work?</li></ol>'
    feedback+=ep.next_link('contents.xhtml','Contents')+src_note
    bodies['feedback']=('<div class="compact">'+feedback+'</div>','chapter')
    def doc(name,body,kind):
        return (name+'.xhtml',titles.get(name, name),ep.page(titles.get(name, name),body,kind))
    bodies['contents']=('','toc')
    docs=[]
    for n in order:
        if n=='cover':
            docs.append(('cover.xhtml',titles['cover'],ep.cover_doc(title)))
        else:
            docs.append(doc(n,*bodies[n]))
    nav=build_nav(docs)
    docs[order.index('contents')]=doc('contents','<div class="compact">'+ep.contents_html(nav)+nxt('contents')+src_note+'</div>','toc')
    ep.write_epub(str(out/'E-ink-Chart-Default-Sample.epub'),meta,docs,images,str(out/'cover.jpg'))
    names=['Line: North pulls away','Ranked bar: North leads December','Slope: North gains 44',
           'Sparkline table: North grows every month','Small multiples: North gains 44; South gains 4.',
           'Observed range: North spans 52-96']
    tilew,tileh,header=680,775,55
    sheet=Image.new('RGB',(2*tilew,3*tileh),'white');dr=ImageDraw.Draw(sheet)
    for i,(c,label) in enumerate(zip(charts,names)):
        x=(i%2)*tilew;y=(i//2)*tileh
        dr.text((x+14,y+12),f'{i+1} · {label}',font=ImageFont.truetype('DejaVuSans-Bold.ttf',25),fill=0)
        chart=Image.open(c['path']).convert('RGB');chart.thumbnail((tilew-28,tileh-header-15))
        sheet.paste(chart,(x+14,y+header))
    sheet.save(out/'contact-default.png')
    print(f'Built {len(docs)} spine documents in {len(nav)} chapters; 6 chart PNGs passed check_png; contact-default.png')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=ROOT/'output/sample',
                        help='output directory for charts, cover, and EPUB')
    args=parser.parse_args()
    try:
        main(args.out)
    except ValueError as exc:
        parser.error(str(exc))