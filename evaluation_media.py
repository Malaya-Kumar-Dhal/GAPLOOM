"""Measured media checks using independent labels and public speech clips."""
import csv,json,time,re,unicodedata
from pathlib import Path
import intelligence,speech
ROOT=Path(__file__).parent
def normalize(value):
    value=unicodedata.normalize('NFKC',value).casefold()
    return re.sub(r'[^\w\s]',' ',value,flags=re.UNICODE).split()
def wer(reference,prediction):
    a,b=normalize(reference),normalize(prediction)
    previous=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        row=[i]
        for j,y in enumerate(b,1):row.append(min(previous[j]+1,row[-1]+1,previous[j-1]+(x!=y)))
        previous=row
    return round(previous[-1]/max(1,len(a)),3)
def run():
    assets=ROOT/'demo_assets';results={}
    for name,expected in [('fictional_readable_gauge.png','readable'),('fictional_blurred_gauge.png','blurred')]:
        start=time.perf_counter();result=intelligence.analyze_file((assets/name).read_bytes(),name)
        results[name]={'quality':result.get('quality'),'quality_expected':expected,'quality_pass':result.get('quality',{}).get('status')==expected,'ocr':result['text']['text'],'ocr_status':result['text']['status'],'latency_ms':round((time.perf_counter()-start)*1000,1)}
    results['readable_fields']={'expected':['PX-17','4.0'],'found':[x for x in ['PX-17','4.0'] if x in results['fictional_readable_gauge.png']['ocr']]}
    pdf=intelligence.pdf_bytes(['Asset PX-17','Pressure 4.0']);results['pdf_text']=intelligence.extract_text(pdf,'dossier.pdf')
    for name,reference in [('synthetic_english_speech.wav','Pump P X seventeen pressure four point zero bar')]:
        start=time.perf_counter();r=speech.transcribe(assets/name);results[name]={'reference':reference,'result':r,'wer':wer(reference,r.get('text','')),'latency_ms':round((time.perf_counter()-start)*1000,1)}
    noise=speech.transcribe(assets/'synthetic_noise_only.wav');results['synthetic_noise_only.wav']={'expected':'no_speech_detected','result':noise['status'],'pass':noise['status']=='no_speech_detected'}
    metadata={row['path']:row['text'] for row in csv.DictReader((ROOT/'evaluation_assets'/'test'/'metadata.tsv').open(encoding='utf-8'),delimiter='\t')}
    for filename in ('cv_000801.mp3','cv_000802.mp3'):
        reference=metadata['audio/'+filename];start=time.perf_counter();r=speech.transcribe(ROOT/'evaluation_assets'/'test'/'audio'/filename)
        results[filename]={'reference':reference,'result':r,'wer':wer(reference,r.get('text','')),'latency_ms':round((time.perf_counter()-start)*1000,1)}
    return results
if __name__=='__main__':print(json.dumps(run(),ensure_ascii=False,indent=2))
