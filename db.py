# ================================================================
# ARQUIVO: db.py
# DESCRIÇÃO: Contém todas as funções de interação com o banco de dados
# ================================================================

import mysql.connector  # Biblioteca para conectar com MySQL
from werkzeug.security import check_password_hash, generate_password_hash  # Para segurança de senhas
from datetime import datetime  # Para manipulação de datas
from config import *  # Importa as configurações do arquivo config.py

# -----------------------------------------------------------------
# Função de conexão com o banco de dados
# -----------------------------------------------------------------
def conectar():
    """
    Estabelece conexão com o banco de dados MySQL.
    Retorna o objeto de conexão se bem-sucedido.
    """
    conexao = mysql.connector.connect(
        host="localhost",      # Endereço do servidor MySQL
        user="root",           # Usuário do banco
        password=PASSWORD,   # variável do config.py
        database=DATABASE   # variável do config.py
    )
    
    # Verifica se a conexão foi estabelecida
    if conexao.is_connected():
        print("Conexão com BD ok!")  # Mensagem de confirmação
    
    return conexao

# ================================================================
# SEÇÃO: FUNÇÕES DE POSTAGENS
# ================================================================

def listar_post():
    """
    Lista todos os posts de usuários ATIVOS.
    Retorna uma lista de dicionários com os posts e informações do autor.
    """
    try:
        with conectar() as conexao:  # Usa context manager para fechar conexão automaticamente
            cursor = conexao.cursor(dictionary=True)  # Cursor que retorna dicionários
            cursor.execute("""
                SELECT p.*, u.username, u.foto, u.ativo, u.nome, u.admin,
                       (SELECT COUNT(*) FROM curtidas c WHERE c.idPost = p.idPost) as total_curtidas,
                       (SELECT COUNT(*) FROM reposts r WHERE r.idPostOriginal = p.idPost) as total_reposts
                FROM post p
                INNER JOIN user u ON u.idUser = p.idUser
                WHERE u.ativo = TRUE  # Apenas usuários ativos
                ORDER BY p.dataPost DESC  # Ordena do mais recente para o mais antigo
            """)
            return cursor.fetchall()  # Retorna todos os resultados
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return []  # Retorna lista vazia em caso de erro

def adicionar_post(titulo, conteudo, idUser):
    """
    Adiciona um novo post ao banco de dados.
    Retorna True se bem-sucedido, False caso contrário.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "INSERT INTO post (titulo, conteudo, idUser) VALUES (%s, %s, %s)"
            cursor.execute(sql, (titulo, conteudo, idUser))
            conexao.commit()  # Salva as alterações no banco
            return True
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return False

def buscar_post_por_id(idPost):
    """
    Busca um post específico pelo seu ID.
    Retorna um dicionário com os dados do post ou None se não encontrado.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = """
                SELECT p.*, u.username, u.foto, u.admin,
                       (SELECT COUNT(*) FROM curtidas c WHERE c.idPost = p.idPost) as total_curtidas,
                       (SELECT COUNT(*) FROM reposts r WHERE r.idPostOriginal = p.idPost) as total_reposts
                FROM post p 
                INNER JOIN user u ON u.idUser = p.idUser 
                WHERE p.idPost = %s
            """
            cursor.execute(sql, (idPost,))
            return cursor.fetchone()  # Retorna apenas um resultado
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return None

def atualizar_post(idPost, titulo, conteudo):
    """
    Atualiza os dados de um post existente.
    Retorna True se bem-sucedido, False caso contrário.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "UPDATE post SET titulo = %s, conteudo = %s WHERE idPost = %s"
            cursor.execute(sql, (titulo, conteudo, idPost))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return False

def excluir_post(idPost):
    """
    Exclui um post do banco de dados.
    Retorna True se bem-sucedido, False caso contrário.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "DELETE FROM post WHERE idPost = %s"
            cursor.execute(sql, (idPost,))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return False

def buscar_posts_por_usuario(idUser):
    """
    Busca todos os posts de um usuário específico.
    Útil para mostrar o perfil de um usuário.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = """
                SELECT p.*, u.username, u.foto, u.admin,
                       (SELECT COUNT(*) FROM curtidas c WHERE c.idPost = p.idPost) as total_curtidas,
                       (SELECT COUNT(*) FROM reposts r WHERE r.idPostOriginal = p.idPost) as total_reposts
                FROM post p 
                INNER JOIN user u ON u.idUser = p.idUser 
                WHERE p.idUser = %s AND u.ativo = TRUE 
                ORDER BY p.dataPost DESC
            """
            cursor.execute(sql, (idUser,))
            return cursor.fetchall()
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return []

# ================================================================
# SEÇÃO: FUNÇÕES DE USUÁRIO
# ================================================================

def adicionar_usuario(nome, username, senha_hash):
    """
    Adiciona um novo usuário ao sistema (cadastro).
    Retorna True se bem-sucedido, "duplicate_user" se usuário já existe, ou False para outros erros.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "INSERT INTO user (nome, username, senha) VALUES (%s, %s, %s)"
            cursor.execute(sql, (nome, username, senha_hash))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        if erro.errno == 1062:  # Código de erro para chave duplicada (username já existe)
            print("Erro: Usuário já existe.")
            return "duplicate_user"
        else:
            print(f"ERRO DE BD! Erro: {erro}")
            return False

def buscar_usuario(username):
    """
    Busca um usuário pelo username para fins de login.
    Retorna os dados do usuário ou None se não encontrado.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = "SELECT idUser, nome, username, senha, ativo, admin FROM user WHERE username = %s"
            cursor.execute(sql, (username,))
            return cursor.fetchone()
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return None

def buscar_dados_perfil(idUser):
    """
    Busca dados completos do usuário para a página de perfil.
    Retorna informações como nome, username, foto, biografia, etc.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = "SELECT idUser, nome, username, foto, biografia, dataCadastro FROM user WHERE idUser = %s"
            cursor.execute(sql, (idUser,))
            return cursor.fetchone()
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return None

def buscar_usuario_por_username(username):
    """
    Busca usuário por username para perfil público.
    Só retorna usuários ativos.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = "SELECT idUser, nome, username, foto, biografia, dataCadastro FROM user WHERE username = %s AND ativo = TRUE"
            cursor.execute(sql, (username,))
            return cursor.fetchone()
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return None

def atualizar_foto_usuario(idUser, filename):
    """
    Atualiza apenas o nome do arquivo da foto no banco de dados.
    Retorna True se bem-sucedido, False caso contrário.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "UPDATE user SET foto = %s WHERE idUser = %s"
            cursor.execute(sql, (filename, idUser))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return False

def atualizar_usuario(idUser, nome, username, biografia=None, senha_hash=None):
    """
    Atualiza os dados do usuário (nome, username, biografia e opcionalmente senha).
    Retorna uma tupla (sucesso, mensagem).
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            
            if senha_hash:
                # Atualiza com nova senha
                sql = "UPDATE user SET nome = %s, username = %s, biografia = %s, senha = %s WHERE idUser = %s"
                cursor.execute(sql, (nome, username, biografia, senha_hash, idUser))
                mensagem = "Dados, biografia e senha atualizados com sucesso!"
            else:
                # Atualiza sem alterar a senha
                sql = "UPDATE user SET nome = %s, username = %s, biografia = %s WHERE idUser = %s"
                cursor.execute(sql, (nome, username, biografia, idUser))
                mensagem = "Dados e biografia atualizados com sucesso!"
                
            conexao.commit()
            return True, mensagem
            
    except mysql.connector.Error as erro:
        # Erro 1062 é DUPLICATE KEY (username já existe)
        if erro.errno == 1062:
            return False, "Erro: O nome de usuário escolhido já está em uso."
        else:
            print(f"ERRO DE BD! Erro: {erro}")
            return False, f"Erro ao atualizar: {erro}"

def listar_usuarios_admin():
    """
    Lista todos os usuários para o painel do administrador.
    Inclui contagem de posts de cada usuário.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            cursor.execute("""
                SELECT u.*, COUNT(p.idPost) AS total_posts
                FROM user u
                LEFT JOIN post p ON p.idUser = u.idUser
                GROUP BY u.idUser
                ORDER BY u.idUser ASC
            """)
            return cursor.fetchall()
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return []

# Alias para compatibilidade - permite usar listar_usuarios() no app.py
listar_usuarios = listar_usuarios_admin 

def alternar_status_usuario(idUser, status):
    """
    Bane (status=False) ou reativa (status=True) um usuário.
    Retorna True se bem-sucedido, False caso contrário.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "UPDATE user SET ativo = %s WHERE idUser = %s"
            cursor.execute(sql, (status, idUser))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return False

def resetar_senha(idUser):
    """
    Reseta a senha do usuário para uma senha padrão ("123456").
    Retorna True se bem-sucedido, False caso contrário.
    """
    try:
        senha_temporaria = "123456"
        senha_hash = generate_password_hash(senha_temporaria)
        
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "UPDATE user SET senha = %s WHERE idUser = %s"
            cursor.execute(sql, (senha_hash, idUser))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return False

def buscar_usuario_por_username_completo(username):
    """
    Busca um usuário com TODOS os campos, incluindo a senha.
    Usada para verificar a senha do administrador.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = "SELECT * FROM user WHERE username = %s"
            cursor.execute(sql, (username,))
            return cursor.fetchone()
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return None

def excluir_usuario_e_posts(idUser):
    """
    Exclui permanentemente um usuário e todos os seus posts.
    Retorna (foto_filename, sucesso) - o nome do arquivo da foto para exclusão no sistema de arquivos.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            
            # 1. Obtém o nome do arquivo da foto antes de excluir
            cursor.execute("SELECT foto FROM user WHERE idUser = %s", (idUser,))
            resultado = cursor.fetchone()
            foto_filename = resultado[0] if resultado and resultado[0] else None 
            
            # 2. Exclui todos os posts do usuário (necessário por causa da Foreign Key)
            cursor.execute("DELETE FROM post WHERE idUser = %s", (idUser,))
            
            # 3. Exclui o usuário
            cursor.execute("DELETE FROM user WHERE idUser = %s", (idUser,))
            
            conexao.commit()
            return foto_filename, True
            
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro ao excluir usuário e posts: {erro}")
        return None, False


#feito por f³l¹¹z

# ================================================================
# SEÇÃO: FUNÇÕES DE CURTIDAS
# ================================================================

def curtir_post(idPost, idUser):
    """
    Adiciona uma curtida a um post.
    Retorna True se bem-sucedido (ou se já tinha curtido), False para outros erros.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "INSERT INTO curtidas (idPost, idUser) VALUES (%s, %s)"
            cursor.execute(sql, (idPost, idUser))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        if erro.errno == 1062:  # Curtida duplicada (já curtiu)
            return True  # Considera como sucesso (já estava curtido)
        print(f"ERRO DE BD! Erro: {erro}")
        return False

def descurtir_post(idPost, idUser):
    """
    Remove uma curtida de um post.
    Retorna True se bem-sucedido, False caso contrário.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "DELETE FROM curtidas WHERE idPost = %s AND idUser = %s"
            cursor.execute(sql, (idPost, idUser))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return False

def verificar_curtida(idPost, idUser):
    """
    Verifica se um usuário já curtiu um determinado post.
    Retorna True se já curtiu, False caso contrário.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "SELECT idCurtida FROM curtidas WHERE idPost = %s AND idUser = %s"
            cursor.execute(sql, (idPost, idUser))
            return cursor.fetchone() is not None  # Retorna True se encontrou algum resultado
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return False

def contar_curtidas_post(idPost):
    """
    Conta quantas curtidas um post tem.
    Retorna o número de curtidas (0 se nenhuma).
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "SELECT COUNT(*) FROM curtidas WHERE idPost = %s"
            cursor.execute(sql, (idPost,))
            resultado = cursor.fetchone()
            return resultado[0] if resultado else 0
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return 0

# ================================================================
# SEÇÃO: FUNÇÕES DE REPOSTS
# ================================================================

def repostar_post(idPostOriginal, idUser):
    """
    Adiciona um repost (compartilhamento) de um post.
    Funciona de forma similar às curtidas.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "INSERT INTO reposts (idPostOriginal, idUser) VALUES (%s, %s)"
            cursor.execute(sql, (idPostOriginal, idUser))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        if erro.errno == 1062:  # Repost duplicado (já repostou)
            return True  # Considera como sucesso
        print(f"ERRO DE BD! Erro: {erro}")
        return False

def desrepostar_post(idPostOriginal, idUser):
    """
    Remove um repost.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "DELETE FROM reposts WHERE idPostOriginal = %s AND idUser = %s"
            cursor.execute(sql, (idPostOriginal, idUser))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return False

def verificar_repost(idPostOriginal, idUser):
    """
    Verifica se um usuário já repostou um post.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "SELECT idRepost FROM reposts WHERE idPostOriginal = %s AND idUser = %s"
            cursor.execute(sql, (idPostOriginal, idUser))
            return cursor.fetchone() is not None
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return False

def contar_reposts_post(idPostOriginal):
    """
    Conta quantos reposts um post tem.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "SELECT COUNT(*) FROM reposts WHERE idPostOriginal = %s"
            cursor.execute(sql, (idPostOriginal,))
            resultado = cursor.fetchone()
            return resultado[0] if resultado else 0
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return 0

def buscar_reposts_por_usuario(idUser):
    """
    Busca todos os posts que um usuário repostou.
    Inclui informações do post original e do autor.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = """
                SELECT r.*, p.titulo, p.conteudo, p.dataPost, 
                       u.username, u.foto, u.nome, u.ativo, u.admin,
                       (SELECT COUNT(*) FROM curtidas c WHERE c.idPost = p.idPost) as total_curtidas,
                       (SELECT COUNT(*) FROM reposts r2 WHERE r2.idPostOriginal = p.idPost) as total_reposts
                FROM reposts r
                INNER JOIN post p ON p.idPost = r.idPostOriginal
                INNER JOIN user u ON u.idUser = p.idUser
                WHERE r.idUser = %s AND u.ativo = TRUE
                ORDER BY r.dataRepost DESC
            """
            cursor.execute(sql, (idUser,))
            return cursor.fetchall()
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return []

def contar_reposts_usuario(idUser):
    """
    Conta quantos reposts um usuário fez.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "SELECT COUNT(*) FROM reposts WHERE idUser = %s"
            cursor.execute(sql, (idUser,))
            resultado = cursor.fetchone()
            return resultado[0] if resultado else 0
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return 0

# ================================================================
# SEÇÃO: FUNÇÕES ADICIONAIS PARA ESTATÍSTICAS
# ================================================================

def contar_posts_usuario(idUser):
    """
    Conta quantos posts um usuário tem.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "SELECT COUNT(*) FROM post WHERE idUser = %s"
            cursor.execute(sql, (idUser,))
            resultado = cursor.fetchone()
            return resultado[0] if resultado else 0
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return 0

def buscar_estatisticas_blog():
    """
    Busca estatísticas gerais do blog:
    - Total de usuários ativos
    - Total de posts
    - Total de usuários banidos
    - Total de curtidas
    - Total de reposts
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            
            # Executa várias consultas para obter diferentes estatísticas
            cursor.execute("SELECT COUNT(*) as total_usuarios FROM user WHERE ativo = TRUE")
            total_usuarios = cursor.fetchone()['total_usuarios']
            
            cursor.execute("SELECT COUNT(*) as total_posts FROM post")
            total_posts = cursor.fetchone()['total_posts']
            
            cursor.execute("SELECT COUNT(*) as total_banidos FROM user WHERE ativo = FALSE")
            total_banidos = cursor.fetchone()['total_banidos']
            
            cursor.execute("SELECT COUNT(*) as total_curtidas FROM curtidas")
            total_curtidas = cursor.fetchone()['total_curtidas']
            
            cursor.execute("SELECT COUNT(*) as total_reposts FROM reposts")
            total_reposts = cursor.fetchone()['total_reposts']
            
            return {
                'total_usuarios': total_usuarios,
                'total_posts': total_posts,
                'total_banidos': total_banidos,
                'total_curtidas': total_curtidas,
                'total_reposts': total_reposts
            }
            
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return {
            'total_usuarios': 0,
            'total_posts': 0,
            'total_banidos': 0,
            'total_curtidas': 0,
            'total_reposts': 0
        }

def verificar_usuario_ativo(idUser):
    """
    Verifica se um usuário existe e está ativo.
    Retorna os dados do usuário se ativo, None caso contrário.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = "SELECT idUser, username, ativo FROM user WHERE idUser = %s"
            cursor.execute(sql, (idUser,))
            usuario = cursor.fetchone()
            return usuario if usuario and usuario['ativo'] else None
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return None

def buscar_posts_mais_curtidos(limite=10):
    """
    Busca os posts mais curtidos do blog.
    Útil para rankings e estatísticas.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = """
                SELECT p.*, u.username, u.foto, u.nome, u.admin,
                       COUNT(c.idCurtida) as total_curtidas
                FROM post p
                INNER JOIN user u ON u.idUser = p.idUser
                LEFT JOIN curtidas c ON c.idPost = p.idPost
                WHERE u.ativo = TRUE
                GROUP BY p.idPost
                ORDER BY total_curtidas DESC
                LIMIT %s
            """
            cursor.execute(sql, (limite,))
            return cursor.fetchall()
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return []

def buscar_posts_mais_repostados(limite=10):
    """
    Busca os posts mais repostados do blog.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = """
                SELECT p.*, u.username, u.foto, u.nome, u.admin,
                       COUNT(r.idRepost) as total_reposts
                FROM post p
                INNER JOIN user u ON u.idUser = p.idUser
                LEFT JOIN reposts r ON r.idPostOriginal = p.idPost
                WHERE u.ativo = TRUE
                GROUP BY p.idPost
                ORDER BY total_reposts DESC
                LIMIT %s
            """
            cursor.execute(sql, (limite,))
            return cursor.fetchall()
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return []

# ================================================================
# SEÇÃO: FUNÇÕES DE ADMINISTRAÇÃO
# ================================================================

def tornar_usuario_admin(idUser):
    """
    Torna um usuário administrador.
    Apenas o admin master pode executar esta função.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "UPDATE user SET admin = TRUE WHERE idUser = %s"
            cursor.execute(sql, (idUser,))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro ao tornar usuário admin: {erro}")
        return False

def remover_admin_usuario(idUser):
    """
    Remove privilégios de administrador de um usuário.
    Apenas o admin master pode executar esta função.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "UPDATE user SET admin = FALSE WHERE idUser = %s"
            cursor.execute(sql, (idUser,))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro ao remover admin: {erro}")
        return False

def verificar_se_usuario_is_admin(idUser):
    """
    Verifica se um usuário é administrador.
    Retorna True se for admin, False caso contrário.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = "SELECT admin FROM user WHERE idUser = %s"
            cursor.execute(sql, (idUser,))
            resultado = cursor.fetchone()
            return bool(resultado['admin']) if resultado else False
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return False

def buscar_usuario_por_id(idUser):
    """
    Busca usuário pelo ID.
    Retorna informações básicas do usuário.
    """
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = "SELECT idUser, nome, username, admin, ativo FROM user WHERE idUser = %s"
            cursor.execute(sql, (idUser,))
            return cursor.fetchone()
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return None

# Função duplicada no código original - deveria ser removida
def listar_usuarios_admin():
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            cursor.execute("""
                SELECT u.*, COUNT(p.idPost) AS total_posts
                FROM user u
                LEFT JOIN post p ON p.idUser = u.idUser
                GROUP BY u.idUser
                ORDER BY u.idUser ASC
            """)
            return cursor.fetchall()
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        return []