"""
banco.py — Conexão central com o banco de dados.
Importado por todos os módulos de funções.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

DATABASE_URL = "sqlite:///projeto_eolico.db"

class Base(DeclarativeBase):
    pass

engine  = create_engine(DATABASE_URL, echo=False)
Session = sessionmaker(bind=engine)

def iniciar_banco():
    """
    Cria todas as tabelas no banco se ainda não existirem.
    Chamado uma vez no início de cada tela_*.py
    """
    import modelos
    Base.metadata.create_all(engine)
    print("✓ Banco de dados pronto: projeto_eolico.db")
