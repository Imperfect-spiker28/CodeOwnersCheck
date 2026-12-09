"""Zero-dependency CODEOWNERS syntax validator and unowned-path coverage auditor."""

from .auditor import CodeOwnersRule, Finding, Report, audit_codeowners, match_owners

__all__ = ["CodeOwnersRule", "Finding", "Report", "audit_codeowners", "match_owners"]
__version__ = "0.1.0"
