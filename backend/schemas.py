from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

Identifier = Annotated[str, Field(pattern=r'^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$')]
Digest = Annotated[str, Field(pattern=r'^[a-f0-9]{64}$')]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)


class ExperimentSpec(StrictModel):
    dataset_id: Literal['authored_v1'] = 'authored_v1'
    case_ids: Annotated[list[Identifier], Field(min_length=1,max_length=50)]
    candidate_aliases: Annotated[list[str], Field(min_length=1,max_length=2)] = ['gpt_oss_20b','qwen_3_8_27b']
    judge_profiles: Annotated[list[str], Field(min_length=1,max_length=2)] = ['gpt_oss_baseline_bounded']
    experiment_mode: Literal['EXPLORATORY_UNREVIEWED','SCIENTIFIC_VALIDATION'] = 'EXPLORATORY_UNREVIEWED'
    execution_kind: Literal['MOCK','LIVE'] = 'MOCK'
    max_attempts: Annotated[int, Field(strict=True,ge=1,le=3)] = 2
    attempt_budget: Annotated[int, Field(strict=True,ge=1,le=600)] | None = None
    authorization_profile: Identifier | None = None
    mock_scenario: Literal['SUCCESS','RETRY_ONCE','UNKNOWN_ONCE','EXHAUSTED'] = 'SUCCESS'
    mock_step_seconds: Annotated[float, Field(strict=True,ge=0,le=.25)] = 0.0

    @field_validator('authorization_profile')
    @classmethod
    def safe_profile_identifier(cls,value):
        if value and any(marker in value for marker in ['gsk_','sk-proj-','ghp_','github_pat_','AKIA']):
            raise ValueError('credential-like identifiers forbidden')
        return value

    @field_validator('case_ids','candidate_aliases','judge_profiles')
    @classmethod
    def unique(cls, values):
        if len(values)!=len(set(values)):raise ValueError('unique identifiers required')
        if any(len(v)>80 for v in values):raise ValueError('bounded identifiers required')
        return values


class CreateExperiment(StrictModel):
    spec: ExperimentSpec
    experiment_id: Identifier | None = None
    idempotency_key: Identifier

    @field_validator('experiment_id')
    @classmethod
    def no_credential_identifier(cls,value):
        if value and any(marker in value for marker in ['gsk_','sk-proj-','ghp_','github_pat_','AKIA']):
            raise ValueError('credential-like identifiers forbidden')
        return value


class ExecuteRequest(StrictModel):
    config_fingerprint: Digest
    max_runtime_seconds: Annotated[float, Field(strict=True,ge=.1,le=300)] = 60.0


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorEnvelope(BaseModel):
    error: ErrorBody
