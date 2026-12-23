"""Local CPU Whisper transcription; output always requires worker confirmation."""
from pathlib import Path
import site, threading
ROOT=Path(__file__).parent
site.addsitedir(str(ROOT/'vendor'))
_model=None
_lock=threading.Lock()
def model_path():
    local=ROOT/'models'/'whisper-small-local'
    if (local/'model.bin').exists():return local
    root=ROOT/'models'/'whisper-small'/'models--Systran--faster-whisper-small'/'snapshots'
    matches=[p for p in root.glob('*') if (p/'model.bin').exists()] if root.exists() else []
    return matches[0] if matches else None
def available():
    try:import faster_whisper
    except ImportError:return False
    return model_path() is not None
def transcribe(path):
    global _model
    if not available():return {'status':'unavailable','reason':'Local Whisper model or runtime missing'}
    import av
    try:
        with av.open(str(path)) as container:
            if container.duration and container.duration>180_000_000:return {'status':'error','reason':'Audio exceeds 3-minute processing limit'}
    except Exception:return {'status':'error','reason':'Audio could not be decoded'}
    from faster_whisper import WhisperModel
    try:
        with _lock:
            if _model is None:_model=WhisperModel(str(model_path()),device='cpu',compute_type='int8',cpu_threads=4)
            segments,info=_model.transcribe(str(path),beam_size=5,vad_filter=True,condition_on_previous_text=False,no_speech_threshold=0.5)
            found=[{'start':round(s.start,2),'end':round(s.end,2),'text':s.text.strip(),'avg_logprob':round(s.avg_logprob,3),'no_speech_prob':round(s.no_speech_prob,3)} for s in segments]
    except Exception:return {'status':'error','reason':'Local speech processing failed'}
    text=' '.join(s['text'] for s in found).strip()
    return {'status':'transcribed' if text else 'no_speech_detected','engine':'faster-whisper small int8 CPU','language':info.language,'language_probability':round(info.language_probability,3),'text':text,'segments':found,'confirmed':False,'warning':'Model output may be wrong, especially for noise and code mixing. Confirm against the original audio.'}
