from copy import deepcopy
from typing import Type, TypedDict

from app.exception import AccessDeniedError, NotFoundError
from app.filters.components import BaseComponentFilter
from app.models.configuration import BuildModel
from app.pagination import BasePaginator, LimitOffsetPaginator
from app.repos.components import BaseComponentRepo, CpuRepo, GpuRepo, MbRepo, PsuRepo, RamRepo, SsdRepo
from app.repos.configuration import ConfigurationRepo
from app.repos.user import UserRepo
from app.rules_engine.compilers.sql import compile_sql_conditions
from app.rules_engine.rule_set import RULES
from app.rules_engine.validator import ConfigurationValidator
from app.schemas.build import BuildRead

config_validator = ConfigurationValidator(rules=RULES)
_COMPONENT_REPOS: dict[str, Type[BaseComponentRepo]] = {
    "cpu": CpuRepo,
    "gpu": GpuRepo,
    "ram": RamRepo,
    "motherboard": MbRepo,
    "psu": PsuRepo,
    "ssd": SsdRepo,
}


class ConfigUpdDict(TypedDict, total=False):
    cpu_id: int | None
    gpu_id: int | None
    ram_id: int | None
    motherboard_id: int | None
    psu_id: int | None
    ssd_id: int | None
    case_id: int | None
    cpu_cooler_id: int | None
    case_fan_id: int | None


def set_none_if_minus_one_helper(conf_upd_dict: ConfigUpdDict):
    conf_upd_dict_copy = deepcopy(conf_upd_dict)
    for key, val in conf_upd_dict_copy.items():
        if val == -1:
            conf_upd_dict_copy[key] = None
    return conf_upd_dict_copy


class ConfigurationService:
    def __init__(
        self,
        conf_repo: ConfigurationRepo,
        user_repo: UserRepo | None = None,
    ) -> None:
        self.conf_repo = conf_repo
        self.user_repo = user_repo

    @staticmethod
    def _to_read(conf: BuildModel) -> BuildRead:
        conf.errors = config_validator.validate(conf).errors
        return BuildRead.model_validate(conf)

    async def list_owned(self, user_id: int) -> list[BuildRead]:
        return [self._to_read(conf) for conf in await self.conf_repo.list_owned(user_id)]

    async def get(self, id: int, user_id: int):
        conf = await self.conf_repo.get_by_id(id=id, user_id=user_id)
        if conf is None:
            raise NotFoundError(f"Configuration id={id} not found")

        return self._to_read(conf)

    async def create(self, user_id: int) -> int:
        config = await self.conf_repo.create(user_id=user_id)
        return config.id

    async def update(self, id: int, user_id: int, conf_upd_dict: ConfigUpdDict):
        """Update configuration components.
        Send only fields to change. Use an ID >= 1 to set a component, or -1 to remove it.
        """
        conf = await self.conf_repo.get_by_id(id=id, user_id=user_id)
        if conf is None:
            raise NotFoundError(f"Configuration id={id} not found")

        if conf_upd_dict:
            conf_upd_dict = set_none_if_minus_one_helper(conf_upd_dict)
            conf = await self.conf_repo.update(id=id, **conf_upd_dict)
            if conf is None:
                raise NotFoundError(f"Configuration id={id} not found")

        return self._to_read(conf)

    async def rename(self, *, id: int, user_id: int, name: str) -> str:
        if await self.conf_repo.get_by_id(id=id, user_id=user_id) is None:
            raise NotFoundError(f"Configuration id={id} not found")
        renamed = await self.conf_repo.update(id=id, name=name)
        if renamed is None:
            raise NotFoundError(f"Configuration id={id} not found")
        return renamed.name

    async def delete(self, id: int, user_id: int) -> int:
        deleted = await self.conf_repo.delete_owned(id=id, user_id=user_id)
        if not deleted:
            raise NotFoundError(f"Configuration id={id} not found")
        return deleted

    async def search_compatible_components(
        self,
        config_id: int,
        user_id: int,
        component_type: str,
        filters: BaseComponentFilter | None = None,
        *,
        paginator: BasePaginator | None = None,
    ):
        """Return a page of candidates that pass all known compatibility checks."""
        repo_class = _COMPONENT_REPOS.get(component_type)
        if repo_class is None:
            raise ValueError(f"Unknown component type: {component_type!r}")
        if filters is not None and filters.Constants.model is not repo_class.model:
            raise ValueError(f"Filters must match component type {component_type!r}")

        configuration = await self.conf_repo.get_by_id(id=config_id, user_id=user_id)
        if configuration is None:
            raise NotFoundError(f"Configuration id={config_id} not found")

        conditions = compile_sql_conditions(
            RULES,
            target=component_type,
            model=repo_class.model,
            configuration=configuration,
        )
        repo = repo_class(
            self.conf_repo.session,
            paginator=paginator if paginator is not None else LimitOffsetPaginator(),
        )
        return await repo.get_paginated_results(filters, conditions=conditions)
