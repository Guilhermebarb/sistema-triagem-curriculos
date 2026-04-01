import os
import sqlite3
from datetime import datetime
from flask import Flask, request, jsonify, render_template, session, redirect, url_for, send_file
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
import pdfplumber

app = Flask(__name__)
# Chave secreta obrigatória para o sistema de Login (Sessões) funcionar
app.secret_key = 'focus_rh_super_secreta_2026'

# Configurações iniciais
UPLOAD_FOLDER = os.path.join('static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
DB_PATH = 'focus_rh.db'

# Garante que as pastas de upload existam
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# 1. Configuração do Banco de Dados
# 1. Configuração do Banco de Dados Atualizada
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 1. Tabela de currículos
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS curriculos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome_arquivo TEXT NOT NULL,
            caminho_arquivo TEXT NOT NULL,
            setor TEXT NOT NULL,
            texto_extraido TEXT NOT NULL,
            data_upload DATETIME NOT NULL
        )
    ''')
    
    # 2. Tabela de setores
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS setores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT UNIQUE NOT NULL,
            slug TEXT UNIQUE NOT NULL
        )
    ''')

    # 3. NOVA Tabela de Usuários
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            senha TEXT NOT NULL
        )
    ''')
    
    # 4. Verifica se já existem setores. Se não, cria os padrões.
    cursor.execute("SELECT COUNT(*) FROM setores")
    if cursor.fetchone()[0] == 0:
        setores_padrao = [
            ('Administrativo', 'administrativo'),
            ('Portaria', 'portaria'),
            ('Limpeza', 'limpeza')
        ]
        cursor.executemany("INSERT INTO setores (nome, slug) VALUES (?, ?)", setores_padrao)

    # 5. CRIAÇÃO DA CONTA ADMIN MASTER
    cursor.execute("SELECT COUNT(*) FROM usuarios WHERE email = 'guilherme@focus.com'")
    if cursor.fetchone()[0] == 0:
        senha_master = generate_password_hash("admin123")
        cursor.execute('''
            INSERT INTO usuarios (nome, email, senha) 
            VALUES (?, ?, ?)
        ''', ('Guilherme (Admin Master)', 'guilherme@focus.com', senha_master))

    conn.commit()
    conn.close()


    # ==========================================
# ROTAS PARA GERENCIAR SETORES
# ==========================================
# ==========================================
# ROTAS DE LOGIN E CADASTRO
# ==========================================

@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    if request.method == 'POST':
        nome = request.form['nome']
        email = request.form['email']
        senha = request.form['senha']
        
        # Criptografa a senha antes de salvar no banco
        senha_hash = generate_password_hash(senha)
        
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("INSERT INTO usuarios (nome, email, senha) VALUES (?, ?, ?)", (nome, email, senha_hash))
            conn.commit()
            conn.close()
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            return "Este email já está cadastrado!", 400

    return render_template('cadastro.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        senha = request.form['senha']
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT id, nome, senha FROM usuarios WHERE email = ?", (email,))
        usuario = cursor.fetchone()
        conn.close()
        
        # Verifica se o usuário existe e se a senha digitada bate com a criptografada
        if usuario and check_password_hash(usuario[2], senha):
            session['usuario_id'] = usuario[0]
            session['usuario_nome'] = usuario[1]
            return redirect(url_for('index'))
        else:
            return "Email ou senha incorretos!", 401

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ==========================================
# ROTA PARA ABRIR PDF NO NAVEGADOR (SEM BAIXAR)
# ==========================================
@app.route('/ver_pdf/<int:id_curriculo>')
def ver_pdf(id_curriculo):
    if 'usuario_id' not in session:
        return redirect(url_for('login'))
        
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT caminho_arquivo FROM curriculos WHERE id = ?", (id_curriculo,))
    resultado = cursor.fetchone()
    conn.close()
    
    if resultado:
        caminho_absoluto = os.path.abspath(resultado[0])
        # O segredo está aqui: as_attachment=False obriga o navegador a desenhar o PDF na tela
        return send_file(caminho_absoluto, mimetype='application/pdf', as_attachment=False)
    return "Currículo não encontrado", 404

    # Rota para renderizar o Dashboard (Painel de Currículos)
@app.route('/')
def index():
    # Se não tiver sessão ativa, manda o intruso para a tela de login
    if 'usuario_id' not in session:
        return redirect(url_for('login'))
    
    # Se estiver logado, passa o nome do usuário para a tela
    return render_template('dashboard.html', nome_usuario=session['usuario_nome'])

@app.route('/api/setores', methods=['GET'])
def listar_setores():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, nome, slug FROM setores ORDER BY nome")
    setores = [{'id': row[0], 'nome': row[1], 'slug': row[2]} for row in cursor.fetchall()]
    conn.close()
    return jsonify(setores)

@app.route('/api/setores', methods=['POST'])
def adicionar_setor():
    dados = request.json
    nome = dados.get('nome')
    if not nome:
        return jsonify({'erro': 'Nome do setor é obrigatório'}), 400
        
    # Cria um slug simples (ex: "Jardinagem" vira "jardinagem")
    slug = nome.lower().replace(" ", "_")
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO setores (nome, slug) VALUES (?, ?)", (nome, slug))
        conn.commit()
        conn.close()
        return jsonify({'mensagem': 'Setor adicionado com sucesso!'}), 201
    except sqlite3.IntegrityError:
        return jsonify({'erro': 'Este setor já existe.'}), 400

# Inicializa o banco ao rodar o script
init_db()

# 3. Rota da API que recebe os uploads do JavaScript
@app.route('/api/upload', methods=['POST'])
def upload_curriculos():
    if 'curriculos' not in request.files:
        return jsonify({'erro': 'Nenhum arquivo enviado.'}), 400
    
    arquivos = request.files.getlist('curriculos')
    setor = request.form.get('setor', 'nao_definido')
    
    # Cria uma subpasta para o setor específico, se não existir
    pasta_setor = os.path.join(app.config['UPLOAD_FOLDER'], setor)
    os.makedirs(pasta_setor, exist_ok=True)

    arquivos_processados = 0
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    for arquivo in arquivos:
        if arquivo.filename == '':
            continue
            
        if arquivo and arquivo.filename.endswith('.pdf'):
            # Limpa o nome do arquivo para evitar problemas no Windows/Linux
            filename = secure_filename(arquivo.filename)
            caminho_completo = os.path.join(pasta_setor, filename)
            
            # Salva o PDF fisicamente na pasta
            arquivo.save(caminho_completo)
            
            # 4. Extração de texto com pdfplumber
            texto_completo = ""
            try:
                with pdfplumber.open(caminho_completo) as pdf:
                    for pagina in pdf.pages:
                        texto_extraido = pagina.extract_text()
                        if texto_extraido:
                            texto_completo += texto_extraido + "\n"
            except Exception as e:
                print(f"Erro ao ler {filename}: {e}")
                # Mesmo se der erro na leitura de um PDF corrompido, salva o arquivo
                texto_completo = "ERRO_NA_EXTRACAO"

            # 5. Salva os dados e o texto no Banco de Dados
            data_atual = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute('''
                INSERT INTO curriculos (nome_arquivo, caminho_arquivo, setor, texto_extraido, data_upload)
                VALUES (?, ?, ?, ?, ?)
            ''', (filename, caminho_completo, setor, texto_completo.lower(), data_atual))
            
            arquivos_processados += 1

    conn.commit()
    conn.close()

    return jsonify({'quantidade': arquivos_processados, 'status': 'sucesso'}), 200

@app.route('/api/buscar', methods=['GET'])
def api_buscar():
    setor = request.args.get('setor')
    data = request.args.get('data')
    keyword = request.args.get('keyword')

    # Na busca, pedimos para o banco trazer o texto_extraido (na posição 5)
    query = "SELECT id, nome_arquivo, caminho_arquivo, setor, data_upload, texto_extraido FROM curriculos WHERE 1=1"
    params = []

    if setor and setor != 'todos':
        query += " AND setor = ?"
        params.append(setor)
    if data:
        query += " AND date(data_upload) >= date(?)"
        params.append(data)
    if keyword:
        query += " AND texto_extraido LIKE ?"
        params.append(f"%{keyword}%")

    query += " ORDER BY data_upload DESC"

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(query, params)
    linhas = cursor.fetchall()
    conn.close()

    resultados = []
    for row in linhas:
        texto_completo = row[5] # Pega o texto inteiro do banco
        
        snippet = "Sem trecho destacado"
        if keyword and keyword.lower() in texto_completo.lower():
            idx = texto_completo.lower().find(keyword.lower())
            inicio = max(0, idx - 50)
            fim = min(len(texto_completo), idx + len(keyword) + 50)
            snippet = texto_completo[inicio:fim].replace('\n', ' ')

        # Formatando a data
        data_formatada = row[4]
        if len(data_formatada) > 10:
            try:
                data_obj = datetime.strptime(row[4], '%Y-%m-%d %H:%M:%S.%f')
                data_formatada = data_obj.strftime('%d/%m/%Y')
            except:
                data_formatada = row[4][:10]

        resultados.append({
            'id': row[0],
            'nome_arquivo': row[1],
            'caminho': row[2],
            'setor': row[3],
            'data_upload': data_formatada,
            'snippet': snippet,
            'texto_completo': texto_completo # Adicionamos o texto no pacote!
        })

    return jsonify(resultados)

@app.route('/ver_pdf/<int:id_curriculo>')
def ver_pdf(id_curriculo):
    if 'usuario_id' not in session:
        return redirect(url_for('login'))
        
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT caminho_arquivo FROM curriculos WHERE id = ?", (id_curriculo,))
    resultado = cursor.fetchone()
    conn.close()
    
    if resultado:
        caminho_absoluto = os.path.abspath(resultado[0])
        # O as_attachment=False é o que FORÇA abrir na aba em vez de baixar
        return send_file(caminho_absoluto, mimetype='application/pdf', as_attachment=False)
    return "Arquivo não encontrado", 404

# NOVA ROTA: Renderiza a tela de Gerenciar Setores
@app.route('/setores')
def setores_page():
    return render_template('setores.html')

@app.route('/api/setores/<int:id>', methods=['PUT'])
def editar_setor(id):
    dados = request.json
    novo_nome = dados.get('nome')
    
    if not novo_nome:
        return jsonify({'erro': 'Nome do setor é obrigatório'}), 400
        
    novo_slug = novo_nome.lower().replace(" ", "_")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Busca o slug antigo para podermos atualizar os currículos ligados a ele
    cursor.execute("SELECT slug FROM setores WHERE id = ?", (id,))
    resultado = cursor.fetchone()
    
    if resultado:
        slug_antigo = resultado[0]
        try:
            # 1. Atualiza o nome na tabela de setores
            cursor.execute("UPDATE setores SET nome = ?, slug = ? WHERE id = ?", (novo_nome, novo_slug, id))
            # 2. Atualiza o setor de todos os currículos que estavam com o nome antigo
            cursor.execute("UPDATE curriculos SET setor = ? WHERE setor = ?", (novo_slug, slug_antigo))
            conn.commit()
            msg = 'Setor atualizado com sucesso!'
        except sqlite3.IntegrityError:
            conn.close()
            return jsonify({'erro': 'Já existe outro setor com este nome.'}), 400
            
    conn.close()
    return jsonify({'mensagem': msg}), 200

@app.route('/api/setores/<int:id>', methods=['DELETE'])
def excluir_setor(id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM setores WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return jsonify({'mensagem': 'Setor excluído!'}), 200

    # ==========================================
# ROTAS PARA GERENCIAR USUÁRIOS (TELA INTERNA)
# ==========================================

@app.route('/usuarios')
def usuarios_page():
    if 'usuario_id' not in session:
        return redirect(url_for('login'))
    return render_template('usuarios.html')

@app.route('/api/usuarios', methods=['GET'])
def api_listar_usuarios():
    if 'usuario_id' not in session:
        return jsonify({'erro': 'Não autorizado'}), 401
        
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, nome, email FROM usuarios ORDER BY nome")
    usuarios = [{'id': row[0], 'nome': row[1], 'email': row[2]} for row in cursor.fetchall()]
    conn.close()
    return jsonify(usuarios)

@app.route('/api/usuarios', methods=['POST'])
def api_criar_usuario():
    if 'usuario_id' not in session:
        return jsonify({'erro': 'Não autorizado'}), 401
        
    dados = request.json
    nome = dados.get('nome')
    email = dados.get('email')
    senha = dados.get('senha')
    
    if not nome or not email or not senha:
        return jsonify({'erro': 'Preencha todos os campos.'}), 400
        
    senha_hash = generate_password_hash(senha)
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO usuarios (nome, email, senha) VALUES (?, ?, ?)", (nome, email, senha_hash))
        conn.commit()
        conn.close()
        return jsonify({'mensagem': 'Usuário cadastrado com sucesso!'}), 201
    except sqlite3.IntegrityError:
        return jsonify({'erro': 'Este e-mail já está em uso por outro usuário.'}), 400

@app.route('/api/usuarios/<int:id>', methods=['DELETE'])
def api_excluir_usuario(id):
    if 'usuario_id' not in session:
        return jsonify({'erro': 'Não autorizado'}), 401
        
    # Trava de segurança: impede que a pessoa exclua a própria conta que está usando
    if id == session['usuario_id']:
        return jsonify({'erro': 'Você não pode excluir o seu próprio usuário.'}), 400

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM usuarios WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return jsonify({'mensagem': 'Usuário excluído!'}), 200

    # ==========================================
# ROTA PARA EXCLUIR CURRÍCULO
# ==========================================
@app.route('/api/excluir_curriculo', methods=['POST'])
def excluir_curriculo():
    if 'usuario_id' not in session:
        return jsonify({'erro': 'Não autorizado'}), 401

    dados = request.json
    caminho = dados.get('caminho')
    
    if not caminho:
        return jsonify({'erro': 'Arquivo não especificado.'}), 400

    # 1. Deleta do Banco de Dados
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM curriculos WHERE caminho_arquivo = ?", (caminho,))
    conn.commit()
    conn.close()

    # 2. Tenta deletar o arquivo físico do Windows
    try:
        caminho_absoluto = os.path.abspath(caminho)
        if os.path.exists(caminho_absoluto):
            os.remove(caminho_absoluto)
    except Exception as e:
        print(f"Aviso: Não foi possível deletar o arquivo físico: {e}")

    return jsonify({'mensagem': 'Currículo excluído com sucesso!'}), 200

if __name__ == '__main__':
    # O host '0.0.0.0' diz ao Flask para aceitar conexões de qualquer IP da sua rede
    app.run(host='10.16.30.69', port=5000, debug=True)