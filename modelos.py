"""
modelos.py — Cada classe aqui vira uma tabela no banco.
Relações reais: Turbina → Parque, Ocorrencia → Turbina, Relatorio → Parque
"""
from sqlalchemy import Column, String, Integer, Float, Boolean, Text, ForeignKey
from banco import Base


class Usuario(Base):
    __tablename__ = "usuarios"
    id          = Column(Integer, primary_key=True, autoincrement=True)
    usuario     = Column(String(100), nullable=False)
    email       = Column(String(200), unique=True, nullable=False)
    telefone    = Column(String(20))
    senha       = Column(String(100))
    tipo_perfil = Column(String(50))


class Drone(Base):
    __tablename__ = "drones"
    id                = Column(String(20), primary_key=True)
    nome              = Column(String(100))
    modulos           = Column(Text)       # ["GPS","Câmera"] → JSON
    sensores          = Column(Text)       # ["Temp","LiDAR"] → JSON
    bateria_lipo      = Column(Integer)
    posicao_gnss      = Column(String(100))
    limite_voo        = Column(Integer)
    alerta_rede       = Column(Boolean, default=False)
    rotas_percorridas = Column(Text)       # lista de rotas → JSON
    status            = Column(String(20), default="ativo")


class Parque(Base):
    __tablename__ = "parques"
    id                     = Column(String(20), primary_key=True)
    nome                   = Column(String(100))
    operadora              = Column(String(100))
    pais                   = Column(String(50))
    estado                 = Column(String(50))
    localizacao            = Column(String(100))
    capacidade_total_mw    = Column(Float)
    producao_atual_mw      = Column(Float)
    eficiencia             = Column(Float)
    velocidade_vento_media = Column(Float)
    data_inauguracao       = Column(String(20))
    status                 = Column(String(20), default="ativo")


class Turbina(Base):
    __tablename__ = "turbinas"
    id                   = Column(String(20), primary_key=True)
    id_parque            = Column(String(20), ForeignKey("parques.id"))   # ← chave estrangeira
    modelo               = Column(String(100))
    fabricante           = Column(String(100))
    capacidade_mw        = Column(Float)
    altura_m             = Column(Float)
    diametro_rotor_m     = Column(Float)
    localizacao_exata    = Column(String(100))
    status               = Column(String(20), default="operacional")
    data_instalacao      = Column(String(20))
    horas_operacao       = Column(Integer,  default=0)
    ultima_manutencao    = Column(String(20))
    historico_incidentes = Column(Text)    # lista de incidentes → JSON


class Ocorrencia(Base):
    __tablename__ = "ocorrencias"
    id               = Column(String(20), primary_key=True)
    data             = Column(String(20))
    horario          = Column(String(10))
    id_turbina       = Column(String(20), ForeignKey("turbinas.id"))      # ← chave estrangeira
    tipo_ave         = Column(String(100))
    quantidade_aves  = Column(Integer)
    metodo_dispersao = Column(String(100))
    eficacia         = Column(Integer)
    detectado_ia     = Column(Boolean,  default=False)
    confianca_ia     = Column(Integer,  default=0)
    resultado        = Column(String(30))
    classificacao    = Column(String(30))
    notas_tecnicas   = Column(Text)        # lista de notas → JSON
    status           = Column(String(20),  default="valido")


class Relatorio(Base):
    __tablename__ = "relatorios"
    id                      = Column(String(20), primary_key=True)
    nome                    = Column(String(200))
    tipo                    = Column(String(20))
    id_parque               = Column(String(20), ForeignKey("parques.id"))  # ← chave estrangeira
    periodo_inicio          = Column(String(20))
    periodo_fim             = Column(String(20))
    custo_kwh               = Column(Float)
    capacidade_parque_mw    = Column(Float)
    downtime_evitado_h      = Column(Float)
    kwh_preservados         = Column(Float)
    economia_estimada       = Column(Float)
    num_ocorrencias         = Column(Integer, default=0)
    eficacia_media          = Column(Float)
    momentos_maior_ativacao = Column(Text)   # lista → JSON
    filtros                 = Column(Text)   # lista → JSON
    data_criacao            = Column(String(20))
    status                  = Column(String(20), default="ativo")
