"""Validated paired cosine and bounded, configuration-bound embedding reuse.

No models, accelerators or network clients are initialized at import time.
"""
from collections import OrderedDict
from dataclasses import asdict, dataclass
import hashlib
import json
from .common import ContractError


def resolve_device(requested='auto', *, allow_cpu_fallback=False, torch_module=None):
    if torch_module is None:
        import torch as torch_module
    if requested not in {'auto', 'cpu', 'cuda', 'mps'}:
        raise ContractError('unsupported embedding device')
    cuda = torch_module.cuda.is_available()
    mps = hasattr(torch_module.backends, 'mps') and torch_module.backends.mps.is_available()
    if requested == 'auto':
        return 'cuda' if cuda else 'mps' if mps else 'cpu'
    if requested == 'cuda' and not cuda or requested == 'mps' and not mps:
        if allow_cpu_fallback:
            return 'cpu'
        raise ContractError('requested embedding accelerator is unavailable')
    return requested


def validate_embeddings(value, count=None, *, check_finite=True):
    import torch
    if not isinstance(value, torch.Tensor) or value.ndim != 2 or value.shape[1] == 0:
        raise ContractError('embeddings must be a two-dimensional tensor with positive dimension')
    if count is not None and len(value) != count:
        raise ContractError('embedding batch size mismatch')
    if not value.is_floating_point() or check_finite and not bool(torch.isfinite(value).all()):
        raise ContractError('embeddings must be finite floating point values')
    return value


def paired_cosine(references, candidates, *, normalized=True):
    """O(Bd), O(B) output; zero vectors score zero, like util.cos_sim.

    FP32 accumulated scores tolerate <=2e-6 rounding outside [-1,1]. Only that
    rounding is clamped. Half/bfloat16 unit vectors are renormalized in FP32
    after validating their quantization tolerance. Material errors fail closed.
    """
    import torch
    import torch.nn.functional as F
    validate_embeddings(references,check_finite=False)
    validate_embeddings(candidates,check_finite=False)
    if references.shape != candidates.shape or references.device != candidates.device:
        raise ContractError('paired embeddings must have identical shapes and devices')
    if references.dtype != candidates.dtype:
        raise ContractError('paired embeddings must have identical precision')
    # FP32 accumulation avoids half-precision reduction/range artifacts.
    a, b = references.float(), candidates.float()
    valid = torch.isfinite(a).all() & torch.isfinite(b).all()
    if normalized:
        tolerance = 2e-3 if references.dtype in {torch.float16, torch.bfloat16} else 2e-5
        for tensor in (a, b):
            norms = torch.linalg.vector_norm(tensor, dim=1)
            valid = valid & ~((norms != 0) & ((norms - 1).abs() > tolerance)).any()
        if references.dtype in {torch.float16, torch.bfloat16}:
            a, b = F.normalize(a, dim=1), F.normalize(b, dim=1)
    else:
        a, b = F.normalize(a, dim=1), F.normalize(b, dim=1)
    values = (a * b).sum(dim=1)
    # One host decision instead of a barrier for every validation on CUDA.
    valid = valid & torch.isfinite(values).all() & ~(values.abs() > 1 + 2e-6).any()
    if not bool(valid):
        raise ContractError('invalid cosine values or non-unit normalized embeddings')
    return values.clamp(-1, 1)


@dataclass(frozen=True)
class EmbeddingConfig:
    model: str
    revision: str
    max_seq_length: int = 384
    normalization: bool = True
    precision: str = 'fp32'
    device: str = 'cpu'
    tokenizer: str = 'model-pinned; default prompt disabled'
    truncation: str = 'longest_first'
    padding: str = 'longest'
    execution: str = 'eval; inference_mode; no autocast; torch backend'

    def __post_init__(self):
        if not self.model or not self.revision or len(self.revision) != 40 or any(c not in '0123456789abcdef' for c in self.revision):
            raise ContractError('immutable embedding revision required for reuse')
        if self.precision not in {'fp32', 'fp16', 'bf16'} or self.max_seq_length <= 0:
            raise ContractError('invalid embedding precision or truncation')
        if self.precision != 'fp32' and self.device != 'cuda':
            raise ContractError('reduced precision is restricted to explicit CUDA benchmarks')

    def key(self, value):
        import torch
        if not isinstance(value, str) or not value.strip():
            raise ContractError('nonempty embedding text required')
        payload = dict(asdict(self), torch_version=torch.__version__,
                       text_sha256=hashlib.sha256(value.encode('utf-8')).hexdigest())
        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


class EmbeddingCache:
    """LRU, bounded by vector count and tensor bytes, all-or-nothing insertion.

    The caller owns one immutable model/config binding. Tensors remain on that
    device; keys include precision/backend/device, preventing cross-device reuse.
    """
    def __init__(self, max_entries=512, max_bytes=16 * 1024 * 1024):
        if max_entries <= 0 or max_bytes <= 0:
            raise ContractError('positive embedding cache bounds required')
        self.max_entries, self.max_bytes = max_entries, max_bytes
        self.values = OrderedDict()
        self.requested = self.hits = self.misses = self.encoded = self.bytes = self.peak_bytes = 0

    def stats(self):
        return dict(requested_text_embeddings=self.requested, cache_hits=self.hits,
                    cache_misses=self.misses, encoded_texts=self.encoded,
                    avoided_encoding_operations=self.hits, cache_bytes=self.bytes,
                    peak_cache_bytes=self.peak_bytes, entries=len(self.values))

    def encode(self, model, texts, config, *, batch_size=32):
        import torch
        if batch_size <= 0:
            raise ContractError('positive embedding batch size required')
        length = getattr(model, 'max_seq_length', config.max_seq_length)
        if length != config.max_seq_length:
            raise ContractError('encoder truncation differs from cache binding')
        keys = [config.key(value) for value in texts]
        if not keys:
            raise ContractError('empty cache request has no known embedding dimension')
        # Snapshot hits so eviction during insertion cannot break current output.
        found = {key: self.values[key] for key in keys if key in self.values}
        missing = {}
        for key, value in zip(keys, texts):
            if key not in found:
                missing.setdefault(key, value)
        self.requested += len(keys)
        self.misses += len(missing)
        self.hits += len(keys) - len(missing)
        fresh = {}
        if missing:
            encoded = model.encode(list(missing.values()), batch_size=batch_size,
                convert_to_tensor=True, normalize_embeddings=config.normalization,
                show_progress_bar=False)
            validate_embeddings(encoded, len(missing))
            expected_dtype = {'fp32': torch.float32, 'fp16': torch.float16, 'bf16': torch.bfloat16}[config.precision]
            if encoded.dtype != expected_dtype or encoded.device.type != config.device:
                raise ContractError('encoder precision/device differs from cache binding')
            if config.normalization:
                paired_cosine(encoded, encoded)  # validate unit/zero contract before publishing
            # Clone vectors: retaining a row view would keep the entire batch alive.
            fresh = {key: row.detach().clone() for key, row in zip(missing, encoded)}
            self.encoded += len(missing)
        for key in found:
            self.values.move_to_end(key)
        for key, value in fresh.items():
            size = value.numel() * value.element_size()
            if size > self.max_bytes:
                continue
            while self.values and (len(self.values) >= self.max_entries or self.bytes + size > self.max_bytes):
                _, old = self.values.popitem(last=False)
                self.bytes -= old.numel() * old.element_size()
            self.values[key] = value
            self.bytes += size
            self.peak_bytes = max(self.peak_bytes, self.bytes)
        return torch.stack([(found if key in found else fresh)[key] for key in keys])
