from flask_sqlalchemy import SQLAlchemy
from datetime import date

db = SQLAlchemy()

class Utilizador(db.Model):
    __tablename__ = 'utilizadores'
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    tipo = db.Column(db.String(20), default='cliente')  # 'cliente' ou 'gestor'
    nif = db.Column(db.String(20), nullable=True)
    telefone = db.Column(db.String(20), nullable=True)

class Veiculo(db.Model):
    __tablename__ = 'veiculos'
    id = db.Column(db.Integer, primary_key=True)
    marca = db.Column(db.String(50), nullable=False)
    modelo = db.Column(db.String(50), nullable=False)
    categoria = db.Column(db.String(20), nullable=False)  # Pequeno, Médio, Grande, SUV, Luxo
    transmissao = db.Column(db.String(20), nullable=False)  # Manual, Automático
    tipo_veiculo = db.Column(db.String(20), nullable=False)  # Carro, Moto
    lotacao = db.Column(db.Integer, nullable=False)
    url_imagem = db.Column(db.String(255), nullable=True)
    valor_diaria = db.Column(db.Float, nullable=False)
    data_ultima_revisao = db.Column(db.Date, nullable=False)
    data_proxima_revisao = db.Column(db.Date, nullable=False)
    data_ultima_inspecao = db.Column(db.Date, nullable=False)
    em_manutencao = db.Column(db.Boolean, default=False)

    def esta_disponivel(self):
        hoje = date.today()
        dias_desde_inspecao = (hoje - self.data_ultima_inspecao).days
        # Bloqueia se estiver em manutenção, se a inspeção tiver +365 dias ou se a revisão expirou
        if self.em_manutencao or dias_desde_inspecao > 365 or self.data_proxima_revisao <= hoje:
            return False
        return True

    def alerta_revisao_5_dias(self):
        hoje = date.today()
        dias_restantes = (self.data_proxima_revisao - hoje).days
        return 0 <= dias_restantes <= 5

    def alerta_expiracao_15_dias(self):
        hoje = date.today()
        dias_revisao = (self.data_proxima_revisao - hoje).days
        dias_inspecao_limite = 365 - (hoje - self.data_ultima_inspecao).days
        return (0 <= dias_revisao <= 15) or (0 <= dias_inspecao_limite <= 15)

class FormaPagamento(db.Model):
    __tablename__ = 'formas_pagamento'
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(50), nullable=False)

class Reserva(db.Model):
    __tablename__ = 'reservas'
    id = db.Column(db.Integer, primary_key=True)
    utilizador_id = db.Column(db.Integer, db.ForeignKey('utilizadores.id'), nullable=False)
    veiculo_id = db.Column(db.Integer, db.ForeignKey('veiculos.id'), nullable=False)
    forma_pagamento_id = db.Column(db.Integer, db.ForeignKey('formas_pagamento.id'), nullable=False)
    data_inicio = db.Column(db.Date, nullable=False)
    data_fim = db.Column(db.Date, nullable=False)
    valor_total = db.Column(db.Float, nullable=False)
    estado = db.Column(db.String(20), default='Ativa')  # 'Ativa' ou 'Cancelada'

    utilizador = db.relationship('Utilizador', backref='reservas')
    veiculo = db.relationship('Veiculo', backref='reservas')
    forma_pagamento = db.relationship('FormaPagamento')