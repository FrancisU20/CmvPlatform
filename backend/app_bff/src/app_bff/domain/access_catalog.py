from types import MappingProxyType
from typing import Final

from app_bff.domain.context_requirement import ContextRequirement
from app_bff.domain.module_name import ModuleName
from app_bff.domain.tenant_operation import TenantOperation

ACCOUNT_ONLY_OPERATIONS: Final = MappingProxyType(
    {
        TenantOperation.GET_ENROLLMENT_OPTIONS.value: ContextRequirement.ACCOUNT_ONLY,
        TenantOperation.START_ENROLLMENT.value: ContextRequirement.ACCOUNT_ONLY,
        TenantOperation.GET_MY_ENROLLMENT.value: ContextRequirement.ACCOUNT_ONLY,
    }
)

OPERATION_OWNERS: Final = MappingProxyType(
    {
        TenantOperation.GET_ENROLLMENT_OPTIONS: ModuleName.ORGANIZATIONS,
        TenantOperation.START_ENROLLMENT: ModuleName.ORGANIZATIONS,
        TenantOperation.GET_MY_ENROLLMENT: ModuleName.ORGANIZATIONS,
        TenantOperation.RESOLVE_MEMBERSHIP_CONTEXT: ModuleName.ORGANIZATIONS,
        TenantOperation.RESOLVE_PERSON_FOR_ACCOUNT: ModuleName.PEOPLE,
    }
)


def required_context(operation: str) -> ContextRequirement:
    return ACCOUNT_ONLY_OPERATIONS.get(operation, ContextRequirement.MEMBER)
