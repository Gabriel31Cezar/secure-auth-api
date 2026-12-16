from app import models  # noqa: F401
from app.config import settings
from app.database import Base, engine
from app.filesearch import models as filesearch_models  # noqa: F401


def get_database_url() -> str:
    """Retorna a URL ativa do banco configurada no .env."""
    return settings.DATABASE_URL


def get_target_metadata():
    """Retorna o MetaData consolidado com todas as tabelas da aplicação."""
    return Base.metadata


def init_db() -> None:
    """Garante que todas as tabelas estejam criadas no banco ativo."""
    Base.metadata.create_all(bind=engine)