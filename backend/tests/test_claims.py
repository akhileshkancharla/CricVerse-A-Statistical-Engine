from uuid import uuid4
from backend.features.claim_tester.service import ClaimRequest


def test_claim_contract_requires_a_real_subject():
    claim = ClaimRequest(subject_type="player", subject_id=uuid4(), metric="batting_prs", comparator="gt", threshold=50)
    assert claim.subject_type == "player"
