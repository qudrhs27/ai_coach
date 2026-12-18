# 프로젝트 환경설정 파일
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    oracle_user: str = Field(alias="ORACLE_USER")
    oracle_password: str = Field(alias="ORACLE_PASSWORD")
    oracle_host: str = Field(alias="ORACLE_HOST")
    oracle_port: str = Field(alias="ORACLE_PORT")
    oracle_service: str = Field(alias="ORACLE_SERVICE")
    openai_api_key: str = Field(alias="OPENAI_API_KEY")
    openai_model: str = Field(alias="OPENAI_MODEL")
    openai_embedding_model: str = Field(alias="OPENAI_EMBEDDING_MODEL")

    @property
    def oracle_dsn(self) -> str:
        return f"{self.oracle_host}:{self.oracle_port}/{self.oracle_service}"

# settings = Settings()

# 함수 실행결과를 캐싱해서 재사용
# 객체 생성 시점 : 함수 최초 호출 시점(지연)
@lru_cache
def get_settings() -> Settings:
    return Settings()