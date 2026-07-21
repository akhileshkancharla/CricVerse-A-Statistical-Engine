from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase


RAW_STAGING = "raw_staging"
CORE = "core"
ANALYTICS = "analytics_core"
APP_STATE = "app_state"


class BaseStaging(DeclarativeBase):
    metadata = MetaData(schema=RAW_STAGING)


class BaseCore(DeclarativeBase):
    metadata = MetaData(schema=CORE)


class BaseAnalytics(DeclarativeBase):
    metadata = MetaData(schema=ANALYTICS)


class BaseAppState(DeclarativeBase):
    metadata = MetaData(schema=APP_STATE)


ALL_METADATA = [BaseStaging.metadata, BaseCore.metadata, BaseAnalytics.metadata, BaseAppState.metadata]
