from typing import Protocol

from app_bff.domain.module_call import ModuleCall
from app_bff.domain.module_name import ModuleName
from app_bff.domain.module_reply import ModuleReply


class ModuleClient(Protocol):
    def call(self, module: ModuleName, call: ModuleCall) -> ModuleReply: ...
