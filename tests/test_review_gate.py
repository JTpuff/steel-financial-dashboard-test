import pytest
from scripts.review_gate import approve


def candidate():
    return {'verification_status': 'candidate', 'review_required': True, 'sha256': 'a' * 64, 'errors': []}


def test_approval_is_not_independent_verification():
    result = approve(candidate(), reviewer='synthetic reviewer', source_page=2, document_sha256='a' * 64)
    assert result['verification_status'] == 'validated' and not result['independently_verified']
    assert result['source_page'] == 2


def test_hash_mismatch():
    with pytest.raises(ValueError, match='hash'):
        approve(candidate(), reviewer='r', source_page=1, document_sha256='b' * 64)


def test_errors_block_approval():
    with pytest.raises(ValueError, match='errors'):
        approve({**candidate(), 'errors': ['corrupt']}, reviewer='r', source_page=1, document_sha256='a' * 64)
