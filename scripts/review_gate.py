"""Record manual review evidence; unauthenticated review is NOT independent verification."""
from datetime import datetime, timezone


def approve(candidate, *, reviewer, source_page, document_sha256, reviewed_at=None):
    if candidate.get('verification_status') != 'candidate' or not candidate.get('review_required'):
        raise ValueError('Not an unverified candidate')
    if candidate.get('sha256') != document_sha256 or len(document_sha256) != 64:
        raise ValueError('Document hash mismatch')
    if not reviewer or not isinstance(source_page, int) or isinstance(source_page, bool) or source_page < 1:
        raise ValueError('Reviewer and source page required')
    if candidate.get('errors'):
        raise ValueError('Cannot approve extraction with errors')
    return {**candidate, 'verification_status': 'validated', 'review_required': False,
            'independently_verified': False, 'reviewer': reviewer, 'source_page': source_page,
            'reviewed_at': reviewed_at or datetime.now(timezone.utc).isoformat()}
