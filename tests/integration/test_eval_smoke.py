"""The eval smoke test inside the test suite (step 2.9): the recorded answers through the real
extraction code on Postgres must give exactly the recorded scores. `make eval-smoke` and the CI
eval-smoke job run the same check through the command line."""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.services.seed import seed_skill_aliases
from eval.gold import load_gold
from eval.replay import SMOKE, Recording, ReplayLLMClient, differences, field_means
from eval.report import EvalRun, Scores
from eval.run_eval import get_eval_user, make_extractor
from eval.runner import run_attempts


def sessions_on(db: Session) -> Any:
    connection = db.connection()
    return lambda: Session(bind=connection, join_transaction_mode="create_savepoint")


def test_replaying_the_smoke_recording_reproduces_its_scores(db: Session) -> None:
    seed_skill_aliases(db)  # normalization runs for real, as in production
    rec = Recording.model_validate_json(SMOKE.read_text(encoding="utf-8"))
    gold = {c.id: c for c in load_gold()}
    cases = [gold[case_id] for case_id in rec.answers]
    client = ReplayLLMClient(rec, cases)

    attempts = run_attempts(
        cases,
        rec.runs,
        make_extractor(sessions_on(db), client, get_eval_user(db), rec.prompt_version),
        workers=1,
    )

    assert all(a.got is not None for a in attempts)
    run = EvalRun(rec.prompt_version, rec.model, rec.runs, cases, attempts, datetime.now(UTC), 0.0)
    assert differences(rec.expected, field_means(Scores(run))) == []
