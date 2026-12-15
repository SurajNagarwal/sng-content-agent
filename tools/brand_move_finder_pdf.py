import copy
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor, white
from reportlab.lib.utils import ImageReader
from pypdf import PdfReader, PdfWriter, Transformation, PageObject
F='/home/claude/sng-content-agent/skills/content-production/assets/fonts/PlusJakartaSans-'
pdfmetrics.registerFont(TTFont('XB',F+'ExtraBold.ttf')); pdfmetrics.registerFont(TTFont('MD',F+'Medium.ttf')); pdfmetrics.registerFont(TTFont('XI',F+'ExtraBoldItalic.ttf'))
NAVY=HexColor('#0B1F3A'); SKY=HexColor('#0EA5E9'); SKYD=HexColor('#0369A1'); SKYL=HexColor('#BAE6FD'); SUN=HexColor('#FFC400'); GRID=HexColor('#ECF4FC'); SL=HexColor('#64748B'); RED=HexColor('#EF4444'); GREEN=HexColor('#10B981')
W,H=1080,572; BAR=32
SRC='/tmp/claude-0/-home-claude-sng-content-agent/c7117cf7-63a2-5343-b770-6db12d7e5029/scratchpad/sp/Move_Finder_XAUUSD_M5.pdf'
HERO='/tmp/claude-0/-home-claude-sng-content-agent/c7117cf7-63a2-5343-b770-6db12d7e5029/scratchpad/sp/hi-04.png'
def bg(c):
    c.setFillColor(white); c.rect(0,0,W,H,fill=1,stroke=0)
    c.setStrokeColor(GRID); c.setLineWidth(1)
    for x in range(0,W,36): c.line(x,0,x,H)
    for y in range(0,H,36): c.line(0,y,W,y)
def mark(c):
    c.setFillColor(SKY); c.circle(W-178,H-34,5,fill=1,stroke=0)
    c.setFillColor(SL); c.setFont('MD',13); c.drawString(W-168,H-38,'SNG Chart Labs')
def footer(c,n=None):
    c.setFillColor(NAVY); c.rect(0,0,W,BAR,fill=1,stroke=0)
    c.setFillColor(SKY); c.rect(0,BAR,W,3,fill=1,stroke=0)
    c.setFillColor(white); c.setFont('XB',12); c.drawString(28,11,'SNG CHART LABS')
    c.setFont('MD',11); c.setFillColor(SKYL); c.drawString(150,11,'Move Finder · XAUUSD M5 · 1 saal ki research   |   @sngchartlab')
    c.setFillColor(SKYL); c.drawRightString(W-28,11,('Page %d   ·   ' % n if n else '')+'Educational research only. Not a signal. Not investment advice.')
def pill(c,x,y,txt,fill,col,size=13,pad=12,h=26):
    c.setFont('XB',size); w=c.stringWidth(txt,'XB',size)+pad*2
    c.setFillColor(fill); c.roundRect(x,y,w,h,h/2,fill=1,stroke=0); c.setFillColor(col); c.drawString(x+pad,y+(h-size)/2+3,txt); return w
def para(c,x,y,text,font='MD',size=14,col=NAVY,width=440,lead=1.45):
    c.setFont(font,size); c.setFillColor(col); words=text.split(); line=''
    for wd in words:
        t=(line+' '+wd).strip()
        if c.stringWidth(t,font,size)>width: c.drawString(x,y,line); y-=size*lead; line=wd
        else: line=t
    if line: c.drawString(x,y,line); y-=size*lead
    return y
def heading(c,x,y,txt,size=30):
    c.setFont('XB',size); c.setFillColor(NAVY); c.drawString(x,y,txt)
out=canvas.Canvas('front.pdf',pagesize=(W,H))
# ---- P1 cover
bg(out); mark(out)
pill(out,48,H-88,'SNG CHART LABS RESEARCH · v1.17',SKYD,white)
out.setFont('XB',62); out.setFillColor(NAVY); out.drawString(46,H-166,'MOVE FINDER')
out.setFont('XI',24); out.setFillColor(SKY); out.drawString(48,H-214,'Bada move shuru kahan se hota hai?')
out.setFont('MD',16); out.setFillColor(NAVY); out.drawString(48,H-250,'Gold (XAUUSD) · 5-minute chart · 1 Dec 2025 – 30 Nov 2026')
y=H-345
for i,(n,l) in enumerate([('9,541','swing points checked'),('1,979','moves 1:2 se 1:5'),('12','mahine ke best moves')]):
    x=48+i*150; out.setFillColor(white); out.setStrokeColor(SKYL); out.setLineWidth(2); out.roundRect(x,y,138,72,12,fill=1,stroke=1)
    out.setFont('XB',28); out.setFillColor(SKYD); out.drawString(x+12,y+36,n); out.setFont('MD',11); out.setFillColor(NAVY); out.drawString(x+12,y+14,l)
out.setFont('XB',17); out.setFillColor(NAVY); out.drawString(48,y-40,'Research, not a signal.')
out.setFont('MD',13); out.setFillColor(SL); out.drawString(48,y-62,'Har chart history hai. Koi profit promise nahi.')
img=ImageReader(HERO); iw,ih=img.getSize(); cw=int(iw*0.72); 
from PIL import Image
im=Image.open(HERO).crop((0,int(ih*0.06),cw,int(ih*0.94))); im.save('hero_crop.png')
iw2,ih2=im.size; dw=470; dh=dw*ih2/iw2; x0=W-48-dw; y0=(H-dh)/2-6
out.setFillColor(HexColor('#DCE8F5')); out.roundRect(x0+4,y0-8,dw,dh,14,fill=1,stroke=0)
out.drawImage('hero_crop.png',x0,y0,dw,dh); out.setStrokeColor(SKYL); out.setLineWidth(3); out.roundRect(x0,y0,dw,dh,10,fill=0,stroke=1)
out.setFont('MD',11); out.setFillColor(SL); out.drawRightString(W-48,y0-20,'Real chart from the study: 16 Jan 2026, NY AM session (historical)')
footer(out); out.showPage()
# ---- P2 how to use
bg(out); mark(out)
heading(out,48,H-80,'Is PDF ko kaise use karein')
out.setFont('XI',18); out.setFillColor(SKY); out.drawString(48,H-108,'Padhna nahi, seekhna hai. 7-din ka plan:')
steps=[('Din 1','Pehla page padho: "har swing pe trade" ka sach. Samjho ki bina filter lambe time mein nuksaan kyun hota hai.'),
('Din 2','"Kaunsi cheez ne odds badle" table: sweep, MSS, FVG ka matlab apne words mein journal mein likho.'),
('Din 3-5','Roz 3 marked charts. Pehle right panel dhak do, khud socho: liquidity kahan thi? Phir lesson padho.'),
('Din 6','Ek purane chart pe khud mark karo: PDH/PDL, Asian high/low, sweep. Sirf paper pe practice.'),
('Din 7','Journal mein likho: kaunsi 3 cheezein sabse zyada repeat hui. Yahi tumhara pehla checklist hai.')]
y=H-150
for i,(d,t) in enumerate(steps):
    out.setFillColor(SKY if i==2 else white); out.setStrokeColor(SKYL); out.setLineWidth(1.5); out.roundRect(48,y-44,490,58,10,fill=1,stroke=1)
    col=white if i==2 else NAVY
    out.setFillColor(SUN); out.roundRect(60,y-12,66,22,11,fill=1,stroke=0); out.setFillColor(NAVY); out.setFont('XB',12); out.drawCentredString(93,y-5,d)
    para(out,138,y-2,t,'MD',12.5,col,388,1.35); y-=70
# legend
lx=580; heading(out,lx,H-80,'Chart pe kya marked hai',24)
leg=[(SKY,'circle','Blue circle','Turning point (BUY ke liye swing low, SELL ke liye swing high). "Sweep" = wick ne level liya aur wapas close hua.'),
(HexColor('#7C3AED'),'line','Purple line','Liquidity level: PDH/PDL, Asian high/low ya pichhla swing.'),
(NAVY,'dash','Dashed MSS / BOS','Doosri side ka last swing, 12 candles ke andar close se toota.'),
(HexColor('#F97316'),'box','Orange box','FVG (imbalance), 6 candles ke andar.'),
(RED,'box','Red box = 1R','Risk: entry se stop tak (stop = wick ke paar ek spread).'),
(GREEN,'box','Green box = 5R','Target zone. Dotted lines 1:1 ... 1:5; tick = pahuncha.'),
(SKY,'tri','Blue triangle','Best price jahan tak move gaya.'),
(NAVY,'x','Black X','End: stop, 5R ya 6 ghante.')]
y=H-120
for col,kind,name,desc in leg:
    out.setFillColor(col); out.setStrokeColor(col); out.setLineWidth(2.5); cx,cy=lx+10,y+4
    if kind=='circle': out.setFillColor(white); out.circle(cx,cy,7,fill=1,stroke=1)
    elif kind=='line': out.line(cx-9,cy,cx+9,cy)
    elif kind=='dash': out.setDash(4,3); out.line(cx-9,cy,cx+9,cy); out.setDash()
    elif kind=='box': out.rect(cx-8,cy-6,16,12,fill=1,stroke=0)
    elif kind=='tri': p=out.beginPath(); p.moveTo(cx-7,cy+6); p.lineTo(cx+7,cy+6); p.lineTo(cx,cy-6); p.close(); out.drawPath(p,fill=1,stroke=0)
    else: out.line(cx-6,cy-6,cx+6,cy+6); out.line(cx-6,cy+6,cx+6,cy-6)
    out.setFont('XB',13); out.setFillColor(NAVY); out.drawString(lx+30,y,name)
    y=para(out,lx+30,y-17,desc,'MD',11.5,SL,440,1.3)-6
para(out,lx,y-4,'Right panel = move shuru hone pe chart pe kya tha, har target pe kya hua, aur lesson. Sab times IST mein.','XB',11.5,SKYD,460,1.3)
footer(out); out.showPage()
# ---- P3 truth + disclaimer
bg(out); mark(out)
heading(out,48,H-80,'Pehle sach padho')
out.setFont('XI',18); out.setFillColor(SKY); out.drawString(48,H-108,'Yeh research hai. Strategy, signal ya tip nahi.')
cards=[('24.4%','Har swing pe trade: 1:2 itni baar pahuncha. Break-even 33% chahiye. Yaani bina filter, lambe time mein nuksaan (avg -0.23R).',RED),
('50%','Jahan sweep + MSS + FVG teeno the, wahan 1:2 tak pahunche (sab points mein 24%). Par yeh conditions swing ke BAAD dikhti hain.',SKYD),
('Live','MSS aur FVG baad mein confirm hote hain, isliye real entry baad mein aur kharab price pe milti hai. Yeh batata hai moves kahan shuru hue, tested edge nahi.',NAVY)]
x=48
for n,t,col in cards:
    out.setFillColor(white); out.setStrokeColor(SKYL); out.setLineWidth(2); out.roundRect(x,250,310,200,14,fill=1,stroke=1)
    out.setFont('XB',40); out.setFillColor(col); out.drawString(x+18,400,n)
    para(out,x+18,372,t,'MD',13,NAVY,274,1.4); x+=332
out.setFillColor(GRID); out.roundRect(48,66,984,160,14,fill=1,stroke=0)
out.setFont('XB',15); out.setFillColor(NAVY); out.drawString(66,202,'Disclaimer (zaroor padho)')
d=('Educational research only: not investment advice, not a trading signal, strategy or recommendation. All charts are historical studies; past moves do not predict future results. '
'SNG Chart Labs does not recommend any broker, app or platform. In India, forex trading is allowed only with RBI-authorised entities, on authorised ETPs or recognised exchanges (NSE, BSE, MSE), '
'for permitted purposes under FEMA. XAUUSD is shown for study only; check the RBI Alert List before using any platform. Trading involves risk of loss. Your decisions are your own.')
para(out,66,180,d,'MD',12,SL,950,1.45)
footer(out); out.showPage()
out.save()
# ---- back page
b=canvas.Canvas('back.pdf',pagesize=(W,H)); bg(b); mark(b)
b.setFont('XB',54); b.setFillColor(NAVY); b.drawString(48,H-150,'Aage kya?')
b.setFont('XI',22); b.setFillColor(SKY); b.drawString(50,H-186,'Main seekh raha hoon, aap bhi seekho.')
items=['Roz Instagram @sngchartlab pe "Missed Move": kal ke real chart pe yahi cheezein step by step, Hinglish mein.',
'"Trade with AI" videos: AI ki madad se chart padhna aur mark karna, bina signals.',
'Doubt ho toh DM karo. Hum concepts samjhate hain (liquidity, sweep, MSS, FVG); trade calls ya tips nahi dete.',
'Apna journal rakho. Har hafte 10 minute review: ek galti chuno, agle hafte sirf wahi sudhaaro.']
y=H-250
for i,t in enumerate(items):
    b.setFillColor(SKY); b.circle(62,y+5,11,fill=1,stroke=0); b.setFillColor(white); b.setFont('XB',12); b.drawCentredString(62,y+1,str(i+1))
    y=para(b,84,y,t,'MD',15,NAVY,560,1.4)-16
b.setFillColor(SKY); b.roundRect(700,250,332,150,16,fill=1,stroke=0)
b.setFont('XB',30); b.setFillColor(white); b.drawString(724,350,'@sngchartlab')
b.setFont('MD',15); b.drawString(724,320,'Instagram · Facebook · YouTube'); b.drawString(724,296,'Follow + Save, roz ek sabak.')
pill(b,724,262,'THANK YOU',SUN,NAVY)
footer(b); b.showPage(); b.save()
# ---- merge with footer bar on original pages
src=PdfReader(SRC); wtr=PdfWriter()
for p in PdfReader('front.pdf').pages: wtr.add_page(p)
for i,p in enumerate(src.pages):
    ov=canvas.Canvas('ov.pdf',pagesize=(W,H)); ov.setFillColor(white); ov.rect(0,0,W,H,fill=1,stroke=0); footer(ov,i+4); ov.save()
    base=PdfReader('ov.pdf').pages[0]
    pw=float(p.mediabox.width); ph=float(p.mediabox.height); s=min(W/pw,(H-BAR-3)/ph)
    base.merge_transformed_page(p,Transformation().scale(s).translate((W-pw*s)/2,BAR+3))
    wtr.add_page(base)
for p in PdfReader('back.pdf').pages: wtr.add_page(p)
wtr.add_metadata({'/Title':'Move Finder: XAUUSD M5, 1 saal ki research | SNG Chart Labs','/Author':'SNG Chart Labs (@sngchartlab)','/Subject':'Educational research, not a signal'})
wtr.compress_identical_objects(); wtr.write('SNG_Chart_Labs_Move_Finder_XAUUSD_M5.pdf'); print(len(wtr.pages))
