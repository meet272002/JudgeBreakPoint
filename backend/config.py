from dataclasses import dataclass, field
import os
from pathlib import Path
from urllib.parse import urlsplit
from Scripts.common import ROOT


@dataclass(frozen=True)
class Settings:
    state_dir: Path = ROOT / '.local-tmp/backend'
    operator_token: str = field(default='', repr=False)
    live_enabled: bool = False
    cors_origins: tuple[str, ...] = ()
    embedding_device: str = 'cpu'
    live_profiles: dict[str, Path] = field(default_factory=dict, repr=False)
    max_body_bytes: int = 65536

    def __post_init__(self):
        state = self.state_dir.resolve()
        # API writes are isolated from accepted datasets/experiments and source.
        if not state.is_relative_to(ROOT / '.local-tmp'):
            raise ValueError('API state must be under project .local-tmp')
        if self.embedding_device not in {'cpu', 'cuda', 'auto'}:
            raise ValueError('invalid embedding device')
        for origin in self.cors_origins:
            parsed = urlsplit(origin)
            if '*' in origin or parsed.scheme not in {'http', 'https'} or not parsed.netloc or parsed.path not in {'','/'} or parsed.username or parsed.password:
                raise ValueError('explicit HTTP origins required')
        if not 1024 <= self.max_body_bytes <= 262144:
            raise ValueError('bounded body size required')

    @classmethod
    def from_env(cls):
        token = os.environ.get('JBP_OPERATOR_TOKEN', '')
        token_file = Path(os.environ.get('JBP_OPERATOR_TOKEN_FILE', str(ROOT/'.local-tmp/backend/operator.token')))
        if not token and token_file.is_file():
            token = token_file.read_text(encoding='utf-8').strip()
        # Server-controlled allowlist; never accept paths in REST request bodies.
        profiles = {}
        if path := os.environ.get('JBP_LIVE_PROFILES_FILE'):
            import json
            profiles = {k: Path(v).resolve() for k,v in json.loads(Path(path).read_text()).items()}
        return cls(state_dir=Path(os.environ.get('JBP_STATE_DIR',str(ROOT/'.local-tmp/backend'))),
            operator_token=token, live_enabled=os.environ.get('JBP_ENABLE_LIVE')=='1',
            cors_origins=tuple(x.strip() for x in os.environ.get('JBP_CORS_ORIGINS','').split(',') if x.strip()),
            embedding_device=os.environ.get('JBP_EMBEDDING_DEVICE','cpu'), live_profiles=profiles)
