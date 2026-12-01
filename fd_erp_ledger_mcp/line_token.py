"""线侧门 K 票校验（本线 erp）——薄适配层，实现与安全面在 `fd-line-auth`。

历史上这里是一份实现，全系七条线各存一份、靠文件头注维持一致。现在唯一的实现
是 `fd_line_auth`；本模块只注入本线的配置（线名与 `FD_ERP_` 环境变量前缀），
并保留调用方与测试用到的模块级名字。
"""

from __future__ import annotations

from fd_line_auth import (
    MAX_TTL_SECONDS,
    LineTokenIdentity,
    LineTokenRejected,
    LineTokenSettings,
    env_names,
    settings_from_env as _settings_from_env,
    verify_line_token,
)

__all__ = [
    "MAX_TTL_SECONDS",
    "ENV_ISSUER",
    "ENV_LINE",
    "ENV_PEM",
    "ENV_JWKS_URI",
    "LineTokenIdentity",
    "LineTokenRejected",
    "LineTokenSettings",
    "settings_from_env",
    "verify_line_token",
]

LINE_NAME = 'erp'

_NAMES = env_names('FD_ERP')
ENV_ISSUER = _NAMES["issuer"]
ENV_LINE = _NAMES["line"]
ENV_PEM = _NAMES["pem"]
ENV_JWKS_URI = _NAMES["jwks_uri"]


def settings_from_env(env: dict[str, str] | None = None) -> LineTokenSettings:
    return _settings_from_env(env, prefix='FD_ERP', default_line=LINE_NAME)
