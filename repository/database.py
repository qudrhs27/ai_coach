# 데이터베이스 연결 설정
from sqlalchemy import create_engine, URL
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from core.config import get_settings
import oracledb

s = get_settings()


database_url = URL.create(
    drivername="oracle+oracledb",
    username=s.oracle_user,
    password=s.oracle_password,
    host=s.oracle_host,
    port=s.oracle_port,
    query={"service_name": s.oracle_service}
)

engine = create_engine(database_url, echo=True)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

# SQLAlchemy ORM 모델 부모 클래스
class Base(DeclarativeBase):
    pass

# def init_db():
#     from repository.models.user import User
#     from repository.models.board import Board
#     from repository.models.comment import Comment
    
#     # Base.metadata 에 등록된 테이블 생성(없을 때만 생성해줌)
#     # 단점 : 컬럼 수정 반영 못해줌 => 다른 도구 필요
#     Base.metadata.create_all(bind=engine)
#     print("테이블 초기화 완료")

# API 요청 하나에서 사용할 DB session 만들어주고 요청이 완료되면 닫기
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


# 커넥션 풀
# OracleVS, OracleSaver 가 사용할 커넥션 풀
def create_oracle_pool(min_size: int=1, max_size: int=4) -> oracledb.ConnectionPool:
    return oracledb.create_pool(
        user=s.oracle_user,
        password=s.oracle_password,
        dsn=s.oracle_dsn,
        min=min_size,
        max=max_size
    )