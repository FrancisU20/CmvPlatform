from types import MappingProxyType
from typing import Final

from app_bff.domain.context_requirement import ContextRequirement

ACCOUNT_ONLY_OPERATIONS: Final = MappingProxyType({"RegisterInTenant": ContextRequirement.ACCOUNT_ONLY})


def required_context(operation: str) -> ContextRequirement:
    return ACCOUNT_ONLY_OPERATIONS.get(operation, ContextRequirement.MEMBER)
