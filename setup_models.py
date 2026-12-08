from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen
import shutil
MODELS = {
    'translation': ('Zoowr/opus-mt-en-zh-ct2-int8','ab1bacf09e2b2666025328d0dbf109503df2cf95','config.json model.bin shared_vocabulary.json source.spm target.spm'),
    'sentiment': ('Xenova/finbert','8f269abebfdd9009d7d9b5e96af7e5c6bfe50b20','config.json tokenizer.json onnx/model_quantized.onnx'),
}
def download(job):
    folder, repo, rev, name = job
    target = Path(__file__).parent/'models'/folder/name
    if target.exists(): return
    target.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(f'https://huggingface.co/{repo}/resolve/{rev}/{name}',timeout=120) as src, target.with_suffix('.part').open('wb') as dst:
        shutil.copyfileobj(src,dst)
    target.with_suffix('.part').replace(target)
    print(folder,name,target.stat().st_size,flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(download,[(folder,repo,rev,name) for folder,(repo,rev,names) in MODELS.items() for name in names.split()]))
