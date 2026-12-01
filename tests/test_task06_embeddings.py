"""Offline tensor/cache tests, plus genuine conditional CUDA execution."""
from dataclasses import replace
from types import SimpleNamespace
import pytest
import torch
from Scripts.common import ContractError
from Scripts.embeddings import EmbeddingCache, EmbeddingConfig, paired_cosine, resolve_device
from Scripts import compute_similarity as stage


REV='e8c3b32edf5434bc2275fc9bab85f82640a19130'


class Encoder:
    max_seq_length=384
    def __init__(self):self.calls=[]
    def encode(self,texts,**kwargs):
        self.calls.append(list(texts))
        return torch.nn.functional.normalize(torch.tensor([[float(len(t)),1.,float(ord(t[0])%7)] for t in texts]),dim=1)


def config(**kwargs):return EmbeddingConfig('TEST_ONLY/model',REV,**kwargs)


def test_pairwise_equivalence_and_order():
    from sentence_transformers.util import cos_sim
    torch.manual_seed(6)
    a=torch.nn.functional.normalize(torch.randn(37,768),dim=1)
    b=torch.nn.functional.normalize(torch.randn(37,768),dim=1)
    assert torch.allclose(paired_cosine(a,b),torch.diagonal(cos_sim(a,b)),atol=2e-6,rtol=0)
    assert not torch.allclose(paired_cosine(a,b),paired_cosine(a,b.flip(0)),atol=1e-3)


def test_zero_vectors_and_unnormalized_option():
    a=torch.tensor([[0.,0.],[2.,0.],[0.,3.]])
    assert paired_cosine(a,a,normalized=False).tolist()==[0.,1.,1.]
    with pytest.raises(ContractError):paired_cosine(a,a)


@pytest.mark.parametrize('a,b',[
    (torch.ones(2),torch.ones(2)),(torch.ones(1,2),torch.ones(2,2)),
    (torch.empty(2,0),torch.empty(2,0)),(torch.ones(1,2),torch.ones(1,3)),
    (torch.tensor([[float('nan'),0.]]),torch.ones(1,2)),
    (torch.tensor([[float('inf'),0.]]),torch.ones(1,2)),
    (torch.ones(1,2,dtype=torch.int64),torch.ones(1,2,dtype=torch.int64)),
    (torch.ones(1,1),torch.ones(1,1,dtype=torch.float64)),
])
def test_invalid_shape_value_precision(a,b):
    with pytest.raises(ContractError):paired_cosine(a,b)


def test_empty_batch_contract():
    assert paired_cosine(torch.empty(0,768),torch.empty(0,768)).shape==(0,)
    assert stage.process_batch([],Encoder())==stage.process_batch_baseline([],Encoder())==[]


def test_invalid_normalized_values_are_not_silently_clipped():
    with pytest.raises(ContractError):paired_cosine(torch.tensor([[1.1,0.]]),torch.tensor([[1.,0.]]))


def test_cache_deduplicates_exact_text_and_preserves_order():
    model=Encoder();cache=EmbeddingCache();cfg=config()
    first=cache.encode(model,['alpha','beta','alpha'],cfg)
    second=cache.encode(model,['beta','alpha'],cfg)
    assert len(model.calls)==1 and model.calls[0]==['alpha','beta']
    assert torch.equal(first[0],first[2]) and torch.equal(second[0],first[1])
    assert cache.stats()==dict(requested_text_embeddings=5,cache_hits=3,cache_misses=2,
        encoded_texts=2,avoided_encoding_operations=3,cache_bytes=24,peak_cache_bytes=24,entries=2)


@pytest.mark.parametrize('changes',[{'revision':'a'*40},{'max_seq_length':128},
    {'normalization':False},{'tokenizer':'DIFFERENT'}, {'truncation':'DIFFERENT'},
    {'padding':'DIFFERENT'},{'execution':'DIFFERENT'},{'model':'TEST_ONLY/other'}])
def test_cache_configuration_invalidation(changes):
    model=Encoder();cache=EmbeddingCache();original=config()
    cache.encode(model,['alpha'],original)
    new=replace(original,**changes)
    if 'max_seq_length' in changes:model.max_seq_length=changes['max_seq_length']
    cache.encode(model,['alpha'],new)
    assert len(model.calls)==2


def test_cache_text_change_and_hash_includes_precision_device():
    cfg=config();assert cfg.key('alpha')!=cfg.key('alpha ')
    assert cfg.key('alpha')!=replace(cfg,device='cuda').key('alpha')
    assert replace(cfg,device='cuda').key('alpha')!=replace(cfg,device='cuda',precision='fp16').key('alpha')


def test_cache_bounds_do_not_break_current_batch():
    cache=EmbeddingCache(max_entries=1,max_bytes=12);model=Encoder()
    got=cache.encode(model,['a','b','a'],config())
    assert len(got)==3 and torch.equal(got[0],got[2])
    assert cache.bytes==12 and len(cache.values)==1
    cache.encode(model,['a'],config())
    assert len(model.calls)==2


def test_failed_partial_and_nonfinite_embeddings_not_cached():
    model=Encoder();cache=EmbeddingCache()
    model.encode=lambda *a,**kw:torch.tensor([[float('nan'),0.]])
    with pytest.raises(ContractError):cache.encode(model,['a'],config())
    assert not cache.values and cache.bytes==cache.encoded==0
    model.encode=lambda *a,**kw:torch.ones(1,2)
    with pytest.raises(ContractError):cache.encode(model,['a','b'],config())
    assert not cache.values


def test_cache_binding_and_precision_fail_closed():
    model=Encoder();cache=EmbeddingCache()
    with pytest.raises(ContractError):cache.encode(model,['a'],config(max_seq_length=128))
    with pytest.raises(ContractError):EmbeddingConfig('x',None)
    with pytest.raises(ContractError):config(precision='fp16')
    with pytest.raises(ContractError):config(precision='int8')
    with pytest.raises(ContractError):cache.encode(model,[''],config())


def test_explicit_device_and_opt_in_cpu_fallback():
    fake=SimpleNamespace(cuda=SimpleNamespace(is_available=lambda:False),backends=SimpleNamespace())
    assert resolve_device('auto',torch_module=fake)=='cpu'
    assert resolve_device('cpu',torch_module=fake)=='cpu'
    with pytest.raises(ContractError):resolve_device('cuda',torch_module=fake)
    assert resolve_device('cuda',allow_cpu_fallback=True,torch_module=fake)=='cpu'
    with pytest.raises(ContractError):resolve_device('invalid',torch_module=fake)


def test_stage_original_and_paired_output_contracts():
    batch=[dict(reference_answer='alpha',candidate_response='beta'),dict(reference_answer='beta',candidate_response='alpha')]
    a=stage.process_batch_baseline(batch,Encoder());b=stage.process_batch(batch,Encoder(),cache=EmbeddingCache(),config=config())
    assert len(a)==len(b)==2
    assert all(r['status']=='success' for r in a+b)
    assert [r['cosine_similarity'] for r in a]==pytest.approx([r['cosine_similarity'] for r in b],abs=2e-6)


def test_benchmark_measurement_accounting():
    from collections import defaultdict
    from Scripts.benchmark_embeddings import measure
    model=Encoder();model.parts=defaultdict(float);model.encoded_texts=0;model.sync=lambda:None
    original=model.encode
    def counted(texts,**kw):
        model.encoded_texts+=len(texts)
        return original(texts,**kw)
    model.encode=counted
    pairs=[dict(pair_id=str(i),reference='shared',candidate='candidate '+str(i)) for i in range(3)]
    row=measure(model,pairs,config(),'paired_cache',2)
    assert row['pairs']==3 and row['encoded_texts']==4 and row['cache']['cache_hits']==2
    assert len(row['scores'])==3 and row['wall_seconds']>0
    assert sum(row['components'][k] for k in ['tokenization_seconds','embedding_compute_seconds',
        'host_to_device_seconds','device_to_host_seconds','similarity_seconds','other_seconds'])==pytest.approx(row['wall_seconds'])


def test_actual_windows_memory_counter():
    import os
    from Scripts.benchmark_embeddings import memory
    if os.name=='nt':
        values=memory()
        assert values['rss_bytes']>0
        assert values['process_lifetime_peak_rss_bytes']>=values['rss_bytes']


@pytest.mark.skipif(not torch.cuda.is_available(),reason='verified CPU-only torch environment: CUDA unavailable; run also in isolated GPU environment')
def test_actual_cuda_pairing_and_precision():
    a=torch.nn.functional.normalize(torch.randn(16,768,device='cuda'),dim=1)
    assert paired_cosine(a,a).device.type=='cuda'
    assert torch.allclose(paired_cosine(a,a),torch.ones(16,device='cuda'),atol=2e-6,rtol=0)
    h=a.half();assert torch.allclose(paired_cosine(h,h),torch.ones(16,device='cuda'),atol=2e-3,rtol=0)
