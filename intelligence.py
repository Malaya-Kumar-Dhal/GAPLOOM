"""Deterministic evidence analysis. Optional providers never silently invent results."""
import io, math, shutil, subprocess, tempfile, os, re, sys, site, csv
from pathlib import Path
ROOT=Path(__file__).parent
if (ROOT/'vendor').exists():site.addsitedir(str(ROOT/'vendor'))
TESSDATA=ROOT/'tessdata'
def tesseract_binary():
    configured=os.environ.get('GAPLOOM_TESSERACT')
    if configured and Path(configured).is_file():return configured
    found=shutil.which('tesseract')
    if found:return found
    standard=Path(os.environ.get('ProgramFiles','C:/Program Files'))/'Tesseract-OCR'/'tesseract.exe'
    return str(standard) if standard.is_file() else None

def blur_score(image_bytes):
    """Variance of the 4-neighbour Laplacian, using Pillow when installed."""
    try:
        from PIL import Image, ImageOps
        im=ImageOps.exif_transpose(Image.open(io.BytesIO(image_bytes))).convert('L')
        im.thumbnail((512,512))
        w,h=im.size
        if w<4 or h<4: return {'status':'unreadable','score':0,'reason':'Image too small'}
        p=im.load();v=[]
        for y in range(1,h-1,2):
            for x in range(1,w-1,2):v.append(4*p[x,y]-p[x-1,y]-p[x+1,y]-p[x,y-1]-p[x,y+1])
        mean=sum(v)/len(v);score=sum((z-mean)**2 for z in v)/len(v)
        return {'status':'blurred' if score<70 else 'readable','score':round(score,1),'reason':'Laplacian variance; threshold is a heuristic, confirm visually'}
    except ImportError:return {'status':'unavailable','reason':'Pillow is not installed'}
    except Exception:return {'status':'unreadable','reason':'Image could not be decoded'}

def extract_text(data, filename):
    """Extract local text only. OCR is optional and never approves observations."""
    suffix=Path(filename).suffix.lower()
    if suffix=='.txt':return {'status':'extracted','engine':'utf-8','text':data.decode('utf-8',errors='replace')[:20000]}
    if suffix=='.pdf':
        try:
            import pypdf
            reader=pypdf.PdfReader(io.BytesIO(data),strict=True)
            if len(reader.pages)>20:return {'status':'error','reason':'PDF exceeds 20 pages'}
            return {'status':'extracted','engine':'pypdf','text':'\n'.join(p.extract_text() or '' for p in reader.pages)[:20000]}
        except ImportError:return {'status':'unavailable','reason':'pypdf is not installed'}
        except Exception:return {'status':'error','reason':'PDF could not be parsed'}
    if suffix in ('.png','.jpg','.jpeg','.webp'):
        binary=tesseract_binary()
        if not binary:return {'status':'unavailable','reason':'Tesseract is not installed'}
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/('image'+suffix);path.write_bytes(data)
            try:
                args=[binary,str(path),'stdout','-l','eng+hin+ori','-c','tessedit_create_tsv=1']
                if TESSDATA.is_dir():args[3:3]=['--tessdata-dir',str(TESSDATA)]
                result=subprocess.run(args,capture_output=True,text=True,timeout=20,check=False,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                if result.returncode:return {'status':'error','reason':'OCR process failed'}
                regions=[]
                for row in csv.DictReader(io.StringIO(result.stdout),delimiter='\t'):
                    word=(row.get('text') or '').strip()
                    if not word:continue
                    try:confidence=float(row['conf'])
                    except (ValueError,TypeError):confidence=-1
                    regions.append({'text':word,'confidence':confidence,'box':[int(row[k]) for k in ('left','top','width','height')]})
                return {'status':'extracted','engine':'tesseract eng+hin+ori','text':' '.join(r['text'] for r in regions)[:20000],'regions':regions[:500], 'confidence_note':'Tesseract word confidence; not verified observation confidence'}
            except subprocess.TimeoutExpired:return {'status':'error','reason':'OCR timeout'}
    return {'status':'unavailable','reason':'No text extractor for this file type'}

def analyze_file(data,filename):
    result={'text':extract_text(data,filename)}
    if Path(filename).suffix.lower() in ('.png','.jpg','.jpeg','.webp'):result['quality']=blur_score(data)
    return result

def pdf_bytes(lines):
    """Produce a simple valid text PDF without an external dependency."""
    def escape(s):return str(s).encode('ascii','replace').decode().replace('\\','\\\\').replace('(','\\(').replace(')','\\)')
    pages=[]
    for offset in range(0,len(lines),45):
        chunk=lines[offset:offset+45]
        stream='BT /F1 10 Tf 42 790 Td 14 TL '+''.join('('+escape(x[:110])+') Tj T* ' for x in chunk)+'ET'
        pages.append(stream.encode('ascii'))
    if not pages:pages=[b'BT /F1 10 Tf 42 790 Td (Empty dossier) Tj ET']
    objects=[b'<< /Type /Catalog /Pages 2 0 R >>',None,b'<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>']
    kids=[]
    for stream in pages:
        pageid=len(objects)+1;contentid=pageid+1;kids.append(f'{pageid} 0 R')
        objects.extend([f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents {contentid} 0 R >>'.encode(),f'<< /Length {len(stream)} >>\nstream\n'.encode()+stream+b'\nendstream'])
    objects[1]=f'<< /Type /Pages /Kids [{" ".join(kids)}] /Count {len(kids)} >>'.encode()
    out=bytearray(b'%PDF-1.4\n');offsets=[0]
    for i,obj in enumerate(objects,1):offsets.append(len(out));out+=f'{i} 0 obj\n'.encode()+obj+b'\nendobj\n'
    start=len(out);out+=f'xref\n0 {len(offsets)}\n0000000000 65535 f \n'.encode()
    for off in offsets[1:]:out+=f'{off:010d} 00000 n \n'.encode()
    out+=f'trailer << /Root 1 0 R /Size {len(offsets)} >>\nstartxref\n{start}\n%%EOF'.encode()
    return bytes(out)
