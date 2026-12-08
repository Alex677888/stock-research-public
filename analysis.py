import json
import re
import statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def technical(bars):
    values=[r[2] for r in bars]
    def change(n):
        return round(100*(values[-1]/values[-1-n]-1),2) if len(values)>n else None
    pct=change(1)
    history=[100*(b/a-1) for a,b in zip(values[-22:-2],values[-21:-1])] if len(values)>=22 else []
    z=(pct-statistics.mean(history))/max(0.01,statistics.stdev(history)) if history else None
    return dict(pct=pct,trends=[change(n) for n in (5,21,126)],alert=(pct is not None and abs(pct)>=5) or (z is not None and abs(z)>=3),z=round(z,2) if z is not None else None)
class Models:
    def __init__(self):
        import ctranslate2
        import sentencepiece as sp
        import onnxruntime as ort
        from tokenizers import Tokenizer
        trans=ROOT/'models/translation'
        self.source=sp.SentencePieceProcessor(model_file=str(trans/'source.spm'))
        self.target=sp.SentencePieceProcessor(model_file=str(trans/'target.spm'))
        self.translator=ctranslate2.Translator(str(trans),device='cpu',compute_type='int8',intra_threads=2)
        folder=ROOT/'models/sentiment'
        self.tokenizer=Tokenizer.from_file(str(folder/'tokenizer.json'))
        self.tokenizer.enable_truncation(max_length=256)
        opts=ort.SessionOptions()
        opts.intra_op_num_threads=2
        self.model=ort.InferenceSession(str(folder/'onnx/model_quantized.onnx'),opts,providers=['CPUExecutionProvider'])
        self.labels=json.loads((folder/'config.json').read_text())['id2label']
    def analyze(self,title):
        import numpy as np
        tokens=self.source.encode(title,out_type=str)+['</s>']
        output=self.translator.translate_batch([tokens],beam_size=3,max_decoding_length=120)[0]
        zh=self.target.decode(output.hypotheses[0])
        enc=self.tokenizer.encode(title)
        inputs=dict(input_ids=[enc.ids],attention_mask=[enc.attention_mask],token_type_ids=[enc.type_ids])
        logits=self.model.run(None,{i.name:np.array(inputs[i.name],dtype='int64') for i in self.model.get_inputs()})[0][0]
        probs=np.exp(logits-logits.max())
        confidence=float(probs.max()/probs.sum())
        label={'positive':'正面','negative':'负面','neutral':'中性'}[self.labels[str(logits.argmax())]]
        event=re.search(r'\b(earnings|lawsuit|merger|acquisition|bankruptcy|forecast|dividend|investigation|recall|guidance|ipo)\b',title,re.I)
        reason='事件词 · '+event[0] if event else ('显著'+label+'情绪' if label!='中性' and confidence>=.90 else '')
        return zh,label,round(confidence,3),reason
