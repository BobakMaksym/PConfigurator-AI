from copy import deepcopy
from typing import TypedDict

from app.exception import NotFoundError, AccessDeniedError
from app.repos.configuration import ConfigurationRepo
from app.repos.user import UserRepo
from app.rules_engine.rule_set import RULES
from app.rules_engine.validator import ConfigurationValidator
from app.schemas.build import BuildRead

config_validator = ConfigurationValidator(rules=RULES)


class ConfigUpdDict(TypedDict):
    cpu_id: int | None
    gpu_id: int | None
    ram_id: int | None
    motherboard_id: int | None
    psu_id: int | None
    ssd_id: int | None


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

    async def get(self, id: int, user_id: int):
        conf = await self.conf_repo.get_by_id(id=id, user_id=user_id)
        if conf is None:
            raise NotFoundError(f"Configuration id={id} not found")

        conf.errors = config_validator.validate(conf).errors
        return BuildRead.model_validate(conf)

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

        conf.errors = config_validator.validate(conf).errors

        return BuildRead.model_validate(conf)

    async def delete(self, id: int, user_id: int) -> int:
        conf = await self.conf_repo.get_by_id(id=id, user_id=user_id)
        if conf is None:
            raise NotFoundError(f"Configuration id={id} not found")

        id = await self.conf_repo.delete(id)
        return id
