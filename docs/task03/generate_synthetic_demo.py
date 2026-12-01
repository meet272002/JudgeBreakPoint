"""Create explicitly synthetic quality/reporting controls; never represents a real pilot."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from Scripts.common import atomic_jsonl
from Scripts.prepare_dataset import prepare
from benchmark_dataset import fixture

if __name__=='__main__':
    folder=ROOT/'docs/task03/synthetic_demo'
    if folder.exists():raise SystemExit('Synthetic demo already exists; preserve it and choose another version.')
    source=ROOT/'tests/fixtures/synthetic/task03_source.jsonl'
    if source.exists():raise SystemExit('Synthetic source fixture already exists.')
    atomic_jsonl(source,fixture(100))
    cases,manifest,quality=prepare(source,folder,synthetic=True,make_figures=True)
    (folder/'PROVENANCE.txt').write_text('SYNTHETIC TEST DATA - NOT EXPERIMENTAL RESULTS\nNo real narratives, human reviews or generated model answers. All labels are unreviewed proposals or unknown.\n',encoding='utf-8')
    print(f'Synthetic fixture: 100 input rows; {len(cases)} retained; {quality["human_review_progress"]}; manifest {manifest["dataset_manifest_id"]}')
