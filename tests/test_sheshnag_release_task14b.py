"""Saved actual release snapshots, no new or simulated inference."""
import json
from pathlib import Path
import shutil
import pytest
from Scripts.common import ContractError
from Scripts.import_sheshnag_release import BUNDLE,install,validate_bundle


def test_read_only_release_import_is_idempotent_without_credentials(tmp_path,monkeypatch):
    monkeypatch.delenv('SHESHNAG_API_KEY',raising=False)
    state=tmp_path/'state'
    first=install(state)
    assert first['network_calls']==first['inference_calls']==0
    assert first['execution_authority_restored'] is False
    before={p.relative_to(state):p.read_bytes() for p in (state/'sheshnag_runs').rglob('*') if p.is_file()}
    assert install(state)==first
    assert before=={p.relative_to(state):p.read_bytes() for p in (state/'sheshnag_runs').rglob('*') if p.is_file()}
    from backend.repository import Repository
    from backend.config import Settings
    repo=Repository(Settings(state_dir=state))
    assert set(repo.sheshnag_ids())==set(first['experiment_ids'])


def test_release_tamper_blocks_all_writes(tmp_path):
    source=tmp_path/'bundle';shutil.copytree(BUNDLE,source)
    candidate=next(source.glob('sheshnag_*/candidate.jsonl'))
    candidate.write_text(candidate.read_text()+'\n')
    with pytest.raises(ContractError,match='hash mismatch'):install(tmp_path/'state',source)
    assert not (tmp_path/'state/sheshnag_runs').exists()


def test_existing_operational_conflict_is_not_overwritten(tmp_path):
    state=tmp_path/'state';install(state)
    candidate=next((state/'sheshnag_runs').glob('*/candidate.jsonl'))
    candidate.write_text('EXISTING_CONFLICT')
    with pytest.raises(ContractError,match='conflicts'):install(state)
    assert candidate.read_text()=='EXISTING_CONFLICT'


def test_release_manifest_cannot_name_private_or_traversal_files(tmp_path):
    source=tmp_path/'bundle';shutil.copytree(BUNDLE,source)
    path=source/'SHESHNAG_RELEASE.json';manifest=json.loads(path.read_text())
    manifest['snapshots'][0]['files']['../policy.json']='SYNTHETIC_INVALID'
    path.write_text(json.dumps(manifest))
    with pytest.raises(ContractError,match='allowlist'):validate_bundle(source)
