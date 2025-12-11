# ================================================================
# ARQUIVO: app.py
# DESCRIÇÃO: Aplicação principal Flask com todas as rotas
# ================================================================

from flask import Flask, render_template, request, redirect, flash, session
from db import *  # Importa todas as funções do arquivo db.py
import mysql.connector
from config import *  # Importa as configurações do arquivo config.py
import os
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from json import JSONEncoder

# -----------------------------------------------------------------
# CONFIGURAÇÃO INICIAL
# -----------------------------------------------------------------
# Acessa variáveis de ambiente
SECRET_KEY = SECRET_KEY  # Chave secreta para sessões
USUARIO_ADMIN = USUARIO_ADMIN  # Nome do admin master
SENHA_ADMIN = SENHA_ADMIN  # Senha do admin master

# Cria a aplicação Flask
app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static/uploads')
app.secret_key = SECRET_KEY  # Define a chave secreta para sessões

# Codificador JSON customizado para lidar com objetos datetime
class CustomJSONEncoder(JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()  # Converte datetime para string ISO
        return super().default(obj)

app.json_encoder = CustomJSONEncoder

# -----------------------------------------------------------------
# CONFIGURAÇÃO PARA UPLOAD DE ARQUIVOS
# -----------------------------------------------------------------

# Usa caminho absoluto para evitar problemas de permissão/paths em
# ambientes como PythonAnywhere. Garante que a pasta exista.
UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}  # Extensões permitidas
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Cria a pasta se não existir (seguro em produção/local)
try:
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
except Exception:
    # Se não for possível criar a pasta, continuamos e deixamos o
    # erro ser tratado no momento do upload (mais informativo nos logs).
    pass

def allowed_file(filename):
    """
    Verifica se um arquivo tem uma extensão permitida.
    """
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# -----------------------------------------------------------------
# FUNÇÃO AUXILIAR PARA VERIFICAR ADMIN (CORRIGIDA)
# -----------------------------------------------------------------

def verificar_admin_force(username):
    """
    Verificação forçada de admin.
    Retorna True se o usuário for admin master OU se tiver admin=True no banco.
    """
    if username == USUARIO_ADMIN:
        return True  # É o admin master
    
    # Busca o usuário no banco
    usuario = buscar_usuario_por_username_completo(username)
    # Garantir que retorna booleano (usa bool() para converter)
    return bool(usuario and usuario.get('admin', False))

# ================================================================
# SEÇÃO: ROTAS PÚBLICAS
# (Acessíveis por qualquer usuário, mesmo deslogado)
# ================================================================

@app.route('/')
def index():
    """
    Rota principal - página inicial do blog.
    Mostra todos os posts de usuários ativos.
    """
    postagens = listar_post()  # Busca todos os posts
    post_vazio = {'titulo': '', 'conteudo': ''}  # Post vazio para formulário
    
    # Buscar dados do perfil do usuário logado (se não for admin)
    usuario_perfil = None
    total_posts_usuario = 0
    
    # CORREÇÃO APLICADA: Garantir que estatisticas_blog nunca seja None
    estatisticas_blog = buscar_estatisticas_blog() or {
        'total_usuarios': 0,
        'total_posts': 0,
        'total_banidos': 0,
        'total_curtidas': 0,
        'total_reposts': 0
    }
    
    # Se o usuário estiver logado
    if 'usuario' in session:
        # Verificar se é admin usando a função auxiliar
        usuario_is_admin = verificar_admin_force(session.get('usuario'))

        # Se não for admin, busca dados do perfil
        if not usuario_is_admin:
            usuario_perfil = buscar_dados_perfil(session.get('idUser'))
            if usuario_perfil:
                total_posts_usuario = contar_posts_usuario(session.get('idUser'))

    # Verificar curtidas e reposts para cada post (se usuário estiver logado e não for admin)
    if 'usuario' in session:
        usuario_is_admin = verificar_admin_force(session.get('usuario'))

        if not usuario_is_admin:
            idUser = session.get('idUser')
            for post in postagens:
                # Marca se o usuário já curtiu ou repostou cada post
                post['ja_curtiu'] = verificar_curtida(post['idPost'], idUser)
                post['ja_repostou'] = verificar_repost(post['idPost'], idUser)
    
    # Renderiza o template index.html com todos os dados
    return render_template('index.html', 
                           postagens=postagens, 
                           post=post_vazio, 
                           usuario_perfil=usuario_perfil,
                           total_posts_usuario=total_posts_usuario,
                           estatisticas_blog=estatisticas_blog)

@app.route('/login', methods=['GET','POST'])
def login():
    """
    Rota de login - autentica usuários no sistema.
    Suporta admin master, admins concedidos e usuários normais.
    """
    if request.method == 'POST':
        username = request.form['user']
        senha = request.form['senha']
        
        # 1. Tenta fazer login como ADMIN MASTER
        if username == USUARIO_ADMIN:
            if senha == SENHA_ADMIN:
                # Configura a sessão para admin master
                session['usuario'] = USUARIO_ADMIN
                session['admin'] = True
                session['idUser'] = 0  # ID especial para admin master
                flash(f"Bem-vindo, Administrador Master!")
                return redirect('/dashboard')
            else:
                flash("Senha de administrador incorreta.")
                return redirect('/login')

        # 2. Tenta fazer login como USUÁRIO NORMAL ou ADMIN CONCEDIDO
        usuario_db = buscar_usuario(username)

        if usuario_db:
            # Verifica se a conta está ativa
            if not usuario_db['ativo']:
                 flash("Sua conta foi desativada. Entre em contato com o administrador.")
                 return redirect('/login')

            # Verifica a senha usando hash
            if check_password_hash(usuario_db['senha'], senha):
                # Configura a sessão
                session['usuario'] = usuario_db['username']
                session['idUser'] = usuario_db['idUser']
                
                # VERIFICAÇÃO CORRIGIDA: Se é admin no banco
                is_admin_banco = bool(usuario_db.get('admin', False))
                session['admin'] = is_admin_banco
                
                # Redireciona baseado no tipo de usuário
                if session['admin']:
                    flash(f"Bem-vindo, Administrador {usuario_db['username']}!")
                    return redirect('/dashboard')
                else:
                    flash(f"Bem-vindo, {usuario_db['username']}!")
                return redirect('/')
            else:
                flash("Senha incorreta.")
                return redirect('/login')
        else:
            flash("Usuário não encontrado.")
            return redirect('/login')
            
    # Se for GET, apenas mostra o formulário de login
    return render_template('login.html')

@app.route('/cadastro', methods=['GET','POST'])
def cadastro():
    """
    Rota de cadastro - cria novos usuários no sistema.
    """
    if request.method == 'POST':
        nome = request.form['nome']
        username = request.form['user']
        senha = request.form['senha']

        # Gera hash seguro da senha
        senha_hash = generate_password_hash(senha)

        # Tenta adicionar o usuário
        resultado = adicionar_usuario(nome, username, senha_hash)
        
        if resultado is True:
            flash("Cadastro realizado com sucesso! Faça seu login.")
            return redirect('/login')
        elif resultado == "duplicate_user":
            flash("Erro: O nome de usuário já existe. Escolha outro.")
        else:
            flash("Erro ao tentar cadastrar o usuário.")

    return render_template('cadastro.html')

@app.route('/logout')
def logout():
    """
    Rota de logout - limpa a sessão e desconecta o usuário.
    """
    session.clear()  # Remove todos os dados da sessão
    flash("Você foi desconectado com sucesso.")
    return redirect('/login')

@app.errorhandler(404)
def page_not_found(error):
    """
    Manipulador de erro 404 - página não encontrada.
    """
    return render_template('erro404.html'), 404

# ================================================================
# SEÇÃO: ROTAS DE POSTAGEM
# (Apenas usuários logados)
# ================================================================

@app.route('/novopost', methods=['POST'])
def novopost():
    """
    Cria um novo post (apenas usuários logados).
    """
    if 'usuario' not in session:
        flash("Acesso negado. Você precisa estar logado para postar.")
        return redirect('/login')
        
    if request.method == 'POST':
        titulo = request.form['titulo']
        conteudo = request.form['conteudo']
        idUser = session.get('idUser')
        
        if adicionar_post(titulo, conteudo, idUser):
            flash("Postagem criada com sucesso!")
        else:
            flash("Erro ao salvar a postagem.")

        return redirect('/')

@app.route('/editarpost/<int:idPost>', methods=['GET','POST'])
def editarpost(idPost):
    """
    Edita um post existente (apenas autor do post).
    """
    if 'usuario' not in session:
        flash("Acesso negado.")
        return redirect('/')

    # Busca o post pelo ID
    post = buscar_post_por_id(idPost)

    # Verifica se o post existe e se o usuário é o autor
    if not post or post['idUser'] != session.get('idUser'):
        flash("Postagem não encontrada ou você não tem permissão para editar.")
        return redirect('/')

    if request.method == 'POST':
        titulo = request.form['titulo']
        conteudo = request.form['conteudo']

        if atualizar_post(idPost, titulo, conteudo):
            flash("Postagem atualizada com sucesso!")
        else:
            flash("Erro ao atualizar a postagem.")
        
        return redirect('/') 

    # Se for GET, mostra o formulário pré-preenchido
    postagens = listar_post()
    return render_template('index.html', postagens=postagens, post=post)

@app.route('/excluirpost/<int:idPost>')
def excluirpost(idPost):
    """
    Exclui um post (autor OU admin).
    """
    if 'usuario' not in session:
        flash("Você precisa estar logado para excluir posts.")
        return redirect('/login')

    post = buscar_post_por_id(idPost)

    if not post:
        flash("Postagem não encontrada.")
        return redirect('/')

    # Verifica permissão: autor OU admin
    is_admin = verificar_admin_force(session.get('usuario'))

    if post['idUser'] == session.get('idUser') or is_admin:
        if excluir_post(idPost):
            flash("Postagem excluída com sucesso!")
        else:
            flash("Erro ao excluir a postagem.")
    else:
        flash("Você não tem permissão para excluir esta postagem.")

    return redirect('/')

# ================================================================
# SEÇÃO: ROTAS DE CURTIDAS E REPOSTS
# (Apenas usuários normais logados - admin não pode)
# ================================================================

@app.route('/curtir_post/<int:idPost>')
def curtir_post_route(idPost):
    """
    Alterna entre curtir e descurtir um post.
    """
    if 'usuario' not in session:
        flash("Você precisa estar logado para curtir posts.")
        return redirect('/login')
    
    # Admin não pode curtir
    is_admin = verificar_admin_force(session.get('usuario'))
    if is_admin:
        flash("Administradores não podem curtir posts.")
        return redirect('/')
    
    idUser = session.get('idUser')
    
    # Verifica se já curtiu para decidir ação
    if verificar_curtida(idPost, idUser):
        # Descurtir
        if descurtir_post(idPost, idUser):
            flash("Post descurtido!")
        else:
            flash("Erro ao descurtir o post.")
    else:
        # Curtir
        if curtir_post(idPost, idUser):
            flash("Post curtido!")
        else:
            flash("Erro ao curtir o post.")
    
    return redirect('/')

@app.route('/repostar_post/<int:idPost>')
def repostar_post_route(idPost):
    """
    Alterna entre repostar e desrepostar um post.
    """
    if 'usuario' not in session:
        flash("Você precisa estar logado para repostar.")
        return redirect('/login')
    
    # Admin não pode repostar
    is_admin = verificar_admin_force(session.get('usuario'))
    if is_admin:
        flash("Administradores não podem repostar.")
        return redirect('/')
    
    idUser = session.get('idUser')
    
    # Verifica se já repostou
    if verificar_repost(idPost, idUser):
        # Desrepostar
        if desrepostar_post(idPost, idUser):
            flash("Repost removido!")
        else:
            flash("Erro ao remover repost.")
    else:
        # Repostar
        if repostar_post(idPost, idUser):
            flash("Post repostado!")
        else:
            flash("Erro ao repostar.")
    
    return redirect('/')

# ================================================================
# SEÇÃO: ROTAS DE PERFIL DE USUÁRIO
# ================================================================

@app.route('/perfil', methods=['GET', 'POST'])
def perfil():
    """
    Página de perfil do usuário logado (não-admin).
    Permite editar dados, biografia e senha.
    """
    if 'usuario' not in session:
        flash("Você precisa estar logado para acessar seu perfil.")
        return redirect('/login')
        
    # Admin é redirecionado para dashboard
    is_admin = verificar_admin_force(session.get('usuario'))
    if is_admin:
        flash("Acesso negado. Administradores usam o Dashboard.")
        return redirect('/dashboard')

    idUser = session.get('idUser')
    
    # Verifica se o usuário está ativo
    usuario_ativo = verificar_usuario_ativo(idUser)
    if not usuario_ativo:
        flash("Sua conta está desativada. Entre em contato com o administrador.")
        return redirect('/')
    
    # Busca dados do usuário
    usuario_dados = buscar_dados_perfil(idUser)
    
    if not usuario_dados:
        flash("Erro ao carregar dados do usuário.")
        return redirect('/')
        
    # Se for POST, processa a atualização
    if request.method == 'POST':
        nome = request.form['nome']
        username = request.form['user']
        biografia = request.form.get('biografia', '')
        senha_nova = request.form['senha']
        
        senha_hash_para_atualizar = None
        if senha_nova:
            senha_hash_para_atualizar = generate_password_hash(senha_nova)
            
        # Atualiza os dados
        sucesso, mensagem = atualizar_usuario(idUser, nome, username, biografia, senha_hash_para_atualizar)
        
        if sucesso:
            session['usuario'] = username  # Atualiza username na sessão
            flash(mensagem)
            usuario_dados = buscar_dados_perfil(idUser)  # Recarrega dados atualizados
        else:
            flash(mensagem)

        return redirect('/perfil')

    return render_template('perfil.html', usuario=usuario_dados)

@app.route('/upload_foto', methods=['POST'])
def upload_foto():
    """
    Faz upload da foto de perfil do usuário.
    """
    if 'usuario' not in session:
        flash("Você precisa estar logado para fazer upload.")
        return redirect('/login')
        
    # Admin não pode alterar foto
    is_admin = verificar_admin_force(session.get('usuario'))
    if is_admin:
        flash("Administradores não podem alterar foto de perfil.")
        return redirect('/dashboard')
        
    idUser = session.get('idUser')
    
    if 'foto' not in request.files:
        flash('Nenhum arquivo enviado.')
        return redirect('/perfil')
        
    file = request.files['foto']
    
    if file.filename == '':
        flash('Nenhum arquivo selecionado.')
        return redirect('/perfil')
        
    if file and allowed_file(file.filename):
        # Renomeia o arquivo para ID do usuário.extensão
        filename = f"{idUser}.{file.filename.rsplit('.', 1)[1].lower()}"
        caminho_completo = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        try:
            file.save(caminho_completo)
        except Exception as e:
            # Loga o erro para ajudar no debug (PythonAnywhere error log)
            print(f"Erro ao salvar arquivo de upload: {e}")
            flash("Erro ao salvar o arquivo no servidor. Verifique permissões e espaço.")
            return redirect('/perfil')

        try:
            if atualizar_foto_usuario(idUser, filename):
                flash("Foto de perfil atualizada com sucesso!")
            else:
                # Se não salvou no banco, remove o arquivo salvo para manter consistência
                if os.path.exists(caminho_completo):
                    os.remove(caminho_completo)
                flash("Erro ao salvar o nome da foto no banco de dados.")
        except Exception as e:
            # Em caso de erro ao atualizar DB, remove arquivo salvo e logue o erro
            print(f"Erro ao atualizar foto no banco: {e}")
            if os.path.exists(caminho_completo):
                os.remove(caminho_completo)
            flash("Erro interno ao atualizar a foto. Veja os logs para detalhes.")
    else:
        flash("Tipo de arquivo não permitido. Use JPG, JPEG, PNG ou GIF.")
        
    return redirect('/perfil')

# ================================================================
# SEÇÃO: ROTAS DO ADMINISTRADOR (DASHBOARD)
# ================================================================

@app.route('/dashboard')
def dashboard():
    """
    Painel de controle do administrador.
    Mostra estatísticas, usuários, posts, etc.
    """
    # Verifica se é admin
    is_admin = verificar_admin_force(session.get('usuario'))
    if not is_admin:
        flash("Acesso negado. Apenas administradores podem acessar a Dashboard.")
        return redirect('/')
        
    # Coleta dados para o dashboard
    usuarios = listar_usuarios()
    posts = listar_post()  
    estatisticas = buscar_estatisticas_blog()
    posts_mais_curtidos = buscar_posts_mais_curtidos(5)
    posts_mais_repostados = buscar_posts_mais_repostados(5)

    return render_template('dashboard.html', 
                         usuarios=usuarios, 
                         posts=posts,
                         estatisticas=estatisticas,
                         posts_mais_curtidos=posts_mais_curtidos,
                         posts_mais_repostados=posts_mais_repostados)

@app.route('/banir_usuario/<int:idUser>/<string:acao>')
def banir_usuario(idUser, acao):
    """
    Bane ou reativa um usuário.
    """
    is_admin = verificar_admin_force(session.get('usuario'))
    if not is_admin:
        flash("Acesso negado.")
        return redirect('/dashboard')
        
    status = acao == 'desbanir'  # True para reativar, False para banir
    
    if alternar_status_usuario(idUser, status):
        mensagem = "Usuário reativado com sucesso!" if status else "Usuário banido com sucesso!"
        flash(mensagem)
    else:
        flash("Erro ao alterar o status do usuário.")
        
    return redirect('/dashboard')

@app.route('/resetar_senha/<int:idUser>')
def resetar_senha_usuario(idUser):
    """
    Reseta a senha de um usuário para "123456".
    """
    is_admin = verificar_admin_force(session.get('usuario'))
    if not is_admin:
        flash("Acesso negado.")
        return redirect('/dashboard')

    if resetar_senha(idUser):
        flash(f"Senha do usuário ID {idUser} resetada para '123456'.")
    else:
        flash("Erro ao resetar a senha.")
        
    return redirect('/dashboard')

@app.route('/excluir_usuario_permanente/<int:idUser>', methods=['POST'])
def excluir_usuario_permanente(idUser):
    """
    Exclui permanentemente um usuário e todos os seus posts.
    Requer confirmação com senha do admin.
    """
    is_admin = verificar_admin_force(session.get('usuario'))
    if not is_admin:
        flash("Acesso negado. Apenas administradores podem executar esta ação.")
        return redirect('/dashboard')
    
    # Verifica senha do admin
    senha_admin_submetida = request.form.get('senha_admin_confirmacao')
    
    if not senha_admin_submetida:
        flash("Você deve fornecer a senha do administrador para confirmar a exclusão.")
        return redirect('/dashboard')

    if senha_admin_submetida == SENHA_ADMIN:
        try:
            # Exclui usuário do banco (retorna nome da foto para exclusão)
            foto_filename, sucesso = excluir_usuario_e_posts(idUser)
            
            if sucesso:
                # Se houver foto, exclui do sistema de arquivos
                if foto_filename:
                    filepath = os.path.join(app.config['UPLOAD_FOLDER'], foto_filename)
                    if os.path.exists(filepath):
                        os.remove(filepath)
                
                flash(f"Usuário ID {idUser} e todos os seus posts excluídos permanentemente com sucesso!")
            else:
                flash(f"Erro ao excluir o usuário ID {idUser} do banco de dados.")
                
        except Exception as e:
            flash(f"Ocorreu um erro inesperado durante a exclusão: {e}")
    else:
        flash("Senha do administrador incorreta. A exclusão foi cancelada.")
        
    return redirect('/dashboard')

# ================================================================
# SEÇÃO: ROTAS PARA GERENCIAR ADMINS
# (Apenas admin master)
# ================================================================

@app.route('/tornar_admin', methods=['POST'])
def tornar_admin():
    """
    Torna um usuário administrador.
    Apenas o admin master pode executar.
    """
    is_admin = verificar_admin_force(session.get('usuario'))
    if not is_admin:
        flash("Acesso negado. Apenas administradores podem executar esta ação.")
        return redirect('/dashboard')
    
    # Verifica se é admin master
    if session.get('usuario') != USUARIO_ADMIN:
        flash("Acesso negado. Apenas o administrador master pode conceder privilégios de administrador.")
        return redirect('/dashboard')
    
    idUser = request.form.get('idUser')
    senha_admin = request.form.get('senha_admin')
    
    if not idUser or not senha_admin:
        flash("Preencha todos os campos.")
        return redirect('/dashboard')
    
    try:
        idUser = int(idUser)
    except ValueError:
        flash("ID do usuário inválido.")
        return redirect('/dashboard')
    
    # Verifica senha do admin
    if senha_admin != SENHA_ADMIN:
        flash("Senha de administrador incorreta.")
        return redirect('/dashboard')
    
    # Verifica se o usuário existe
    usuario = buscar_usuario_por_id(idUser)
    if not usuario:
        flash("Usuário não encontrado.")
        return redirect('/dashboard')
    
    if not usuario['ativo']:
        flash("Não é possível tornar um usuário banido em administrador.")
        return redirect('/dashboard')
    
    if usuario['admin']:
        flash("Este usuário já é administrador.")
        return redirect('/dashboard')
    
    # Torna o usuário admin
    if tornar_usuario_admin(idUser):
        flash(f"Usuário {usuario['username']} (ID: {idUser}) agora é administrador!")
    else:
        flash("Erro ao tornar o usuário administrador.")
    
    return redirect('/dashboard')

@app.route('/remover_admin', methods=['POST'])
def remover_admin():
    """
    Remove privilégios de admin de um usuário.
    Apenas o admin master pode executar.
    """
    is_admin = verificar_admin_force(session.get('usuario'))
    if not is_admin:
        flash("Acesso negado. Apenas administradores podem executar esta ação.")
        return redirect('/dashboard')
    
    # Verifica se é admin master
    if session.get('usuario') != USUARIO_ADMIN:
        flash("Acesso negado. Apenas o administrador master pode remover privilégios de administrador.")
        return redirect('/dashboard')
    
    idUser = request.form.get('idUser')
    senha_admin = request.form.get('senha_admin')
    
    if not idUser or not senha_admin:
        flash("Preencha todos os campos.")
        return redirect('/dashboard')
    
    try:
        idUser = int(idUser)
    except ValueError:
        flash("ID do usuário inválido.")
        return redirect('/dashboard')
    
    # Verifica senha do admin
    if senha_admin != SENHA_ADMIN:
        flash("Senha de administrador incorreta.")
        return redirect('/dashboard')
    
    # Verifica se o usuário existe
    usuario = buscar_usuario_por_id(idUser)
    if not usuario:
        flash("Usuário não encontrado.")
        return redirect('/dashboard')
    
    if not usuario['admin']:
        flash("Este usuário não é administrador.")
        return redirect('/dashboard')
    
    # Não permitir remover o próprio admin (admin master)
    if usuario['username'] == USUARIO_ADMIN:
        flash("Não é possível remover o administrador master.")
        return redirect('/dashboard')
    
    # Não permitir remover o próprio admin (usuários admin normais)
    if idUser == session.get('idUser'):
        flash("Você não pode remover seus próprios privilégios de administrador.")
        return redirect('/dashboard')
    
    # Remove admin
    if remover_admin_usuario(idUser):
        flash(f"Privilégios de administrador removidos de {usuario['username']} (ID: {idUser})!")
    else:
        flash("Erro ao remover privilégios de administrador.")
    
    return redirect('/dashboard')

#feito por f³l¹¹z

# ================================================================
# SEÇÃO: ROTAS ADICIONAIS
# ================================================================

@app.route('/adicionar_biografia')
def adicionar_biografia():
    """
    Redireciona para a página de perfil quando o usuário clica em adicionar biografia.
    """
    if 'usuario' not in session:
        flash("Você precisa estar logado para adicionar uma biografia.")
        return redirect('/login')
        
    is_admin = verificar_admin_force(session.get('usuario'))
    if is_admin:
        flash("Administradores não podem adicionar biografia.")
        return redirect('/dashboard')
        
    flash("Complete sua biografia no perfil!")
    return redirect('/perfil')

@app.route('/perfil/<string:username>')
def perfil_publico(username):
    """
    Página pública de perfil de usuário.
    Mostra posts, reposts e informações públicas do usuário.
    """
    # Busca dados do usuário pelo username
    usuario = buscar_usuario_por_username(username)
    
    if not usuario:
        flash("Usuário não encontrado.")
        return redirect('/')
    
    # Coleta dados para o perfil
    posts_usuario = buscar_posts_por_usuario(usuario['idUser'])
    reposts_usuario = buscar_reposts_por_usuario(usuario['idUser'])
    total_posts = contar_posts_usuario(usuario['idUser'])
    total_reposts = contar_reposts_usuario(usuario['idUser'])
    
    return render_template('perfil_visualizacao.html', 
                         usuario=usuario, 
                         posts_usuario=posts_usuario,
                         reposts_usuario=reposts_usuario,
                         total_posts=total_posts,
                         total_reposts=total_reposts)

@app.route('/estatisticas')
def estatisticas():
    """
    Página de estatísticas detalhadas do blog.
    Apenas para administradores.
    """
    is_admin = verificar_admin_force(session.get('usuario'))
    if not is_admin:
        flash("Acesso negado. Apenas administradores podem ver estatísticas detalhadas.")
        return redirect('/')
    
    estatisticas_blog = buscar_estatisticas_blog()
    posts_mais_curtidos = buscar_posts_mais_curtidos(10)
    posts_mais_repostados = buscar_posts_mais_repostados(10)
    usuarios_ativos = listar_usuarios_admin()
    
    return render_template('estatisticas.html',
                         estatisticas=estatisticas_blog,
                         posts_mais_curtidos=posts_mais_curtidos,
                         posts_mais_repostados=posts_mais_repostados,
                         usuarios_ativos=usuarios_ativos)

@app.route('/debug_admin')
def debug_admin():
    """
    Rota de debug para verificar informações de admin.
    Útil para solução de problemas.
    """
    if 'usuario' not in session:
        return "Não logado"
    
    usuario_atual = buscar_usuario_por_username_completo(session.get('usuario'))
    is_admin = verificar_admin_force(session.get('usuario'))

    debug_info = {
        'usuario_session': session.get('usuario'),
        'admin_session': session.get('admin'),
        'idUser_session': session.get('idUser'),
        'usuario_banco': usuario_atual,
        'is_admin_function': is_admin,
        'USUARIO_ADMIN_env': USUARIO_ADMIN,
        'SENHA_ADMIN_env': '***' if SENHA_ADMIN else None
    }
    
    return f"""
    <pre>
    Debug Info:
    {debug_info}
    </pre>
    <a href="/">Voltar</a>
    """

# ================================================================
# SEÇÃO: CONTEXT PROCESSOR
# (Disponibiliza funções globalmente para todos os templates)
# ================================================================

@app.context_processor
def utility_processor():
    """
    Context Processor - adiciona funções e variáveis a todos os templates.
    """
    def verificar_curtida_context(idPost, idUser):
        return verificar_curtida(idPost, idUser)
    
    def verificar_repost_context(idPost, idUser):
        return verificar_repost(idPost, idUser)
    
    def contar_reposts_usuario_context(idUser):
        return contar_reposts_usuario(idUser)
    
    def buscar_usuario_por_username_completo_context(username):
        return buscar_usuario_por_username_completo(username)
    
    # FUNÇÃO CORRIGIDA: Verificar se é admin
    def is_admin_context():
        if 'usuario' not in session:
            return False
        return verificar_admin_force(session.get('usuario'))

    # Retorna um dicionário com todas as funções/variáveis disponíveis
    return dict(
        verificar_curtida=verificar_curtida_context,
        verificar_repost=verificar_repost_context,
        contar_reposts_usuario=contar_reposts_usuario_context,
        buscar_reposts_por_usuario=buscar_reposts_por_usuario,
        buscar_usuario_por_username_completo=buscar_usuario_por_username_completo_context,
        USUARIO_ADMIN=USUARIO_ADMIN,
        is_admin=is_admin_context  
    )

# Ponto de entrada da aplicação
if __name__ == '__main__':
    app.run(debug=True)  # Inicia o servidor Flask com modo debug ativado