"""Generate clearly labeled fictional visual/noise stress fixtures."""
from pathlib import Path
import struct,zlib,math,wave

OUT=Path(__file__).parent/'demo_assets';OUT.mkdir(exist_ok=True)
FONT={'P':['11110','10001','11110','10000','10000'],'X':['10001','01010','00100','01010','10001'],'1':['00100','01100','00100','00100','01110'],'7':['11111','00001','00010','00100','00100'],'4':['10010','10010','11111','00010','00010'],'0':['01110','10001','10001','10001','01110'],'.':['00000','00000','00000','00000','00100'],'-':['00000','00000','11111','00000','00000'],' ':['00000']*5}
def png(path,blur=False):
    w,h=360,120;pix=[[248]*w for _ in range(h)]
    def draw(txt,y):
        x=22
        for ch in txt:
            for yy,row in enumerate(FONT[ch]):
                for xx,v in enumerate(row):
                    if v=='1':
                        for dy in range(5):
                            for dx in range(5):pix[y+yy*5+dy][x+xx*5+dx]=22
            x+=32
    draw('PX-17',20);draw('4.0',72)
    if blur:
        original=[r[:] for r in pix]
        for y in range(8,h-8):
            for x in range(8,w-8):pix[y][x]=sum(original[yy][xx] for yy in range(y-7,y+8) for xx in range(x-7,x+8))//225
    raw=b''.join(b'\x00'+bytes(row) for row in pix)
    def chunk(tag,data):return struct.pack('!I',len(data))+tag+data+struct.pack('!I',zlib.crc32(tag+data)&0xffffffff)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!2I5B',w,h,8,0,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
png(OUT/'fictional_readable_gauge.png');png(OUT/'fictional_blurred_gauge.png',True)
try:
    import sys,site
    site.addsitedir(str(Path(__file__).parent/'vendor'))
    from PIL import Image,ImageDraw,ImageFont,ImageFilter
    im=Image.new('RGB',(840,480),'#e7e6de');draw=ImageDraw.Draw(im)
    draw.rounded_rectangle((30,25,810,455),radius=15,fill='#f9f8f1',outline='#35423e',width=8)
    font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',72)
    sub=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',38)
    draw.text((80,78),'PX-17',font=font,fill='#1b2724')
    draw.text((80,250),'4.0 bar',font=font,fill='#1b2724')
    draw.text((80,385),'FICTIONAL DEMO GAUGE',font=sub,fill='#35423e')
    im.save(OUT/'fictional_readable_gauge.png')
    im.filter(ImageFilter.GaussianBlur(radius=14)).save(OUT/'fictional_blurred_gauge.png')
except (ImportError,OSError):pass
(OUT/'fictional_permit.txt').write_text('FICTIONAL DEMO ONLY\nWork permit reference: WP-22\nAsset: PX-17\n',encoding='utf-8')
(OUT/'code_mixed_transcript.txt').write_text('FICTIONAL TRANSCRIPT FIXTURE; not an automatic recognition result.\nPump PX-17 ka pressure four bar hai. Photo mein five bar lag raha hai; please verify.\n',encoding='utf-8')
with wave.open(str(OUT/'synthetic_noise_only.wav'),'wb') as f:
    f.setnchannels(1);f.setsampwidth(2);f.setframerate(16000)
    f.writeframes(b''.join(struct.pack('<h',int(1500*math.sin(2*math.pi*(310+i%90)*i/16000))) for i in range(16000)))
(OUT/'README.md').write_text('All files here are synthetic fictional fixtures. The WAV is noise only, not speech. The transcript is written text, not a model output.\n',encoding='utf-8')
print('Generated fictional demo assets')
