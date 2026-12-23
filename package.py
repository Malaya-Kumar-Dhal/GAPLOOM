"""Create a source-only deliverable ZIP, excluding runtime evidence and secrets."""
from pathlib import Path
import zipfile
root=Path(__file__).parent
included=['app.py','intelligence.py','speech.py','evaluation.py','evaluation_media.py','create_demo_assets.py','test_core.py','test_http.py','package.py','index.html','enhancements.js','graph.js','README.md','BUILD_PROGRESS.md','requirements-optional.txt','.env.example','.gitignore','Procfile']
included += [str(p.relative_to(root)) for p in (root/'demo_assets').glob('*') if p.is_file()]
included += [str(p.relative_to(root)) for p in (root/'outputs').glob('*') if p.is_file() and p.name!='GAPLOOM.zip']
included += [str(p.relative_to(root)) for p in (root/'evaluation_assets'/'test'/'audio').glob('*.mp3')]
included += ['evaluation_assets/test/metadata.tsv','evaluation_assets/README.md']
included += [str(p.relative_to(root)) for p in (root/'tessdata').glob('*.traineddata')]
included += [str(p.relative_to(root)) for p in (root/'models'/'whisper-small-local').glob('*') if p.is_file()]
included += [str(p.relative_to(root)) for p in (root/'vendor').rglob('*') if p.is_file() and '__pycache__' not in p.parts]
target=root/'outputs'/'GAPLOOM.zip'
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as archive:
    for name in included:archive.write(root/name,name)
with zipfile.ZipFile(target) as archive:
    failure=archive.testzip()
    if failure:raise RuntimeError('Corrupt archive member: '+failure)
print(f'{target} ({len(included)} files, {target.stat().st_size} bytes)')
