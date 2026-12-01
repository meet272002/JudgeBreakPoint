"""Offline release checks; Unicode fixtures and genuine saved read-only data."""
import hashlib
from pathlib import Path
import pytest
from Scripts.common import ROOT,ContractError,strict_loads
from Scripts.identity import fingerprint,registered_text_fingerprint


def test_unicode_legacy_hash_is_explicit_and_locale_independent():
    raw='Synthetic café\r\n'.encode('utf-8')
    assert registered_text_fingerprint(raw)==fingerprint('Synthetic café\n')
    assert registered_text_fingerprint(raw,'cp1252')==fingerprint(raw.decode('cp1252').replace('\r\n','\n'))
    assert registered_text_fingerprint(raw)!=registered_text_fingerprint(raw,'cp1252')


def test_registered_hash_rejects_invalid_bytes_and_arbitrary_codecs():
    with pytest.raises(ContractError):registered_text_fingerprint(b'\xff','cp1252')
    with pytest.raises(ContractError):registered_text_fingerprint(b'Synthetic','utf-7')


def test_actual_frozen_bundle_imports_without_keys_and_keeps_all_50(tmp_path,monkeypatch):
    from Scripts.import_sheshnag_release import install
    from backend.config import Settings
    from backend.repository import Repository
    monkeypatch.delenv('GROQ_API_KEY',raising=False);monkeypatch.delenv('SHESHNAG_API_KEY',raising=False)
    bundle=ROOT/'experiment_runs/sheshnag_final_release'
    if not bundle.exists():pytest.skip('Final actual release evidence is not present')
    state=tmp_path/'state';first=install(state,bundle);assert install(state,bundle)==first
    repo=Repository(Settings(state_dir=state));identifier='sheshnag_ca1240b4c660c109'
    repo.projection.ensure(identifier)
    assert repo.db.evaluations(identifier)['total']==50
    assert first['network_calls']==first['inference_calls']==0 and first['execution_authority_restored'] is False


def test_legacy_release_raw_hash_stops_changed_file(tmp_path):
    import shutil,json
    from Scripts.import_sheshnag_release import validate_bundle
    from backend.config import Settings
    from backend.repository import Repository
    source=ROOT/'experiment_runs/sheshnag_final_release'
    if not source.exists():pytest.skip('Final actual release evidence is not present')
    dest=tmp_path/'state/sheshnag_runs';dest.mkdir(parents=True)
    identifier='sheshnag_ca1240b4c660c109';shutil.copytree(source/identifier,dest/identifier)
    candidate=dest/identifier/'candidate.jsonl';candidate.write_bytes(candidate.read_bytes()+b'\n')
    repo=Repository(Settings(state_dir=tmp_path/'state'))
    with pytest.raises(ContractError,match='files changed'):repo.projection.ensure(identifier)
