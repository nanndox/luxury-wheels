from flask import Flask, render_template, request, redirect, url_for, session, flash, send_file
from database import db, Utilizador, Veiculo, FormaPagamento, Reserva
from export_utils import exportar_para_excel_ou_csv
from datetime import datetime, date
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'luxury_wheels_jonathan_2026'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///luxury_wheels.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

@app.before_request
def inicializar_bd():
    if not os.path.exists('luxury_wheels.db'):
        with app.app_context():
            db.create_all()
            
            # Formas de Pagamento Iniciais
            if not FormaPagamento.query.first():
                db.session.add_all([
                    FormaPagamento(nome='Cartão de Crédito'),
                    FormaPagamento(nome='MBWay'),
                    FormaPagamento(nome='Multibanco')
                ])
                
                # Conta de Gestor por Omisso
                gestor = Utilizador(nome='Jonathan Dias (Gestor)', email='admin@luxury.pt', password='admin', tipo='gestor')
                db.session.add(gestor)
                
                # Povoamento Inicial de Veículos para Testes
                hoje = date.today()
                v1 = Veiculo(
                    marca='BMW', modelo='Série 4 Cabriolé', categoria='Luxo',
                    transmissao='Automático', tipo_veiculo='Carro', lotacao=4,
                    valor_diaria=120.0, data_ultima_revisao=hoje,
                    data_proxima_revisao=datetime(2027, 8, 10).date(),
                    data_ultima_inspecao=hoje, url_imagem=''
                )
                v2 = Veiculo(
                    marca='Mercedes', modelo='Class A', categoria='Médio',
                    transmissao='Manual', tipo_veiculo='Carro', lotacao=5,
                    valor_diaria=65.0, data_ultima_revisao=hoje,
                    data_proxima_revisao=datetime(2026, 8, 15).date(), # Gera alerta de 5 dias
                    data_ultima_inspecao=hoje, url_imagem=''
                )
                db.session.add_all([v1, v2])
                db.session.commit()

# --- AUTENTICAÇÃO ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = Utilizador.query.filter_by(email=email, password=password).first()
        if user:
            session['user_id'] = user.id
            session['user_nome'] = user.nome
            session['user_tipo'] = user.tipo
            return redirect(url_for('index'))
        flash('Credenciais incorretas.')
    return render_template('login.html')

@app.route('/registo', methods=['GET', 'POST'])
def registo():
    if request.method == 'POST':
        u = Utilizador(
            nome=request.form['nome'],
            email=request.form['email'],
            password=request.form['password'],
            nif=request.form['nif'],
            telefone=request.form['telefone']
        )
        db.session.add(u)
        db.session.commit()
        flash('Registo efetuado! Pode entrar agora.')
        return redirect(url_for('login'))
    return render_template('registo.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

# --- PROPOSTA A: CLIENTE / WEBSITE ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/veiculos')
def veiculos():
    cat = request.args.get('categoria')
    trans = request.args.get('transmissao')
    tipo = request.args.get('tipo_veiculo')
    
    q = Veiculo.query
    if cat: q = q.filter_by(categoria=cat)
    if trans: q = q.filter_by(transmissao=trans)
    if tipo: q = q.filter_by(tipo_veiculo=tipo)
    
    # Filtra apenas veículos disponíveis pelas regras de negócio
    lista = [v for v in q.all() if v.esta_disponivel()]
    return render_template('veiculos.html', veiculos=lista)

@app.route('/reservar/<int:veiculo_id>', methods=['GET', 'POST'])
def reservar(veiculo_id):
    if 'user_id' not in session: return redirect(url_for('login'))
    
    veiculo = Veiculo.query.get_or_404(veiculo_id)
    formas = FormaPagamento.query.all()
    
    if request.method == 'POST':
        d_in = datetime.strptime(request.form['data_inicio'], '%Y-%m-%d').date()
        d_fim = datetime.strptime(request.form['data_fim'], '%Y-%m-%d').date()
        dias = (d_fim - d_in).days
        
        if dias <= 0:
            flash('A data de fim deve ser posterior à data de início.')
            return redirect(url_for('reservar', veiculo_id=veiculo_id))
            
        r = Reserva(
            utilizador_id=session['user_id'],
            veiculo_id=veiculo.id,
            forma_pagamento_id=int(request.form['forma_pagamento']),
            data_inicio=d_in, data_fim=d_fim,
            valor_total=dias * veiculo.valor_diaria
        )
        db.session.add(r)
        db.session.commit()
        flash('Reserva realizada com sucesso!')
        return redirect(url_for('minhas_reservas'))
        
    return render_template('reservar.html', veiculo=veiculo, formas=formas)

@app.route('/minhas-reservas')
def minhas_reservas():
    if 'user_id' not in session: return redirect(url_for('login'))
    lista = Reserva.query.filter_by(utilizador_id=session['user_id']).all()
    return render_template('minhas_reservas.html', reservas=lista)

@app.route('/cancelar-reserva/<int:reserva_id>')
def cancelar_reserva(reserva_id):
    r = Reserva.query.get_or_404(reserva_id)
    if r.utilizador_id == session.get('user_id'):
        r.estado = 'Cancelada'
        db.session.commit()
        flash('Reserva cancelada.')
    return redirect(url_for('minhas_reservas'))

# --- PROPOSTA B: DASHBOARD GESTOR ---
@app.route('/admin')
def admin_dashboard():
    if session.get('user_tipo') != 'gestor':
        flash('Acesso restrito a gestores.')
        return redirect(url_for('index'))
        
    hoje = date.today()
    veiculos_todos = Veiculo.query.all()
    clientes = Utilizador.query.filter_by(tipo='cliente').all()
    reservas = Reserva.query.all()
    
    alertas_5d = [v for v in veiculos_todos if v.alerta_revisao_5_dias()]
    alertas_15d = [v for v in veiculos_todos if v.alerta_expiracao_15_dias()]
    faturamento = sum(r.valor_total for r in reservas if r.estado == 'Ativa' and r.data_inicio.month == hoje.month)
    
    return render_template('admin_dashboard.html',
                           veiculos=veiculos_todos, clientes=clientes,
                           reservas=reservas, alertas_5d=alertas_5d,
                           alertas_15d=alertas_15d, faturamento=faturamento)

@app.route('/admin/manutencao/<int:veiculo_id>')
def alternar_manutencao(veiculo_id):
    if session.get('user_tipo') != 'gestor': return redirect(url_for('index'))
    v = Veiculo.query.get_or_404(veiculo_id)
    v.em_manutencao = not v.em_manutencao
    db.session.commit()
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/exportar/<tabela>/<formato>')
def exportar(tabela, formato):
    if session.get('user_tipo') != 'gestor': return redirect(url_for('index'))
    mapa = {'veiculos': Veiculo, 'clientes': Utilizador, 'reservas': Reserva}
    if tabela in mapa:
        path = exportar_para_excel_ou_csv(mapa[tabela], formato=formato, filename=tabela)
        return send_file(path, as_attachment=True)
    return redirect(url_for('admin_dashboard'))

if __name__ == '__main__':
    app.run(debug=True)