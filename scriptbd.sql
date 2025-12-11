DROP DATABASE IF EXISTS blog_feliz;
CREATE DATABASE blog_feliz;

USE blog_feliz;

CREATE TABLE user (
    idUser INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(50) NOT NULL,
    username VARCHAR(15) NOT NULL UNIQUE,
    senha VARCHAR(255) NOT NULL,
    foto VARCHAR(100),
    dataCadastro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ativo BOOLEAN DEFAULT 1,
    biografia VARCHAR(500),
    admin BOOLEAN DEFAULT 0
);

CREATE TABLE post(
    idPost INT PRIMARY KEY AUTO_INCREMENT,
    titulo VARCHAR(150) NOT NULL,
    conteudo TEXT NOT NULL,
    dataPost TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    idUser INT,
    FOREIGN KEY (idUser) REFERENCES user(idUser)
);

CREATE TABLE curtidas (
    idCurtida INT PRIMARY KEY AUTO_INCREMENT,
    idPost INT NOT NULL,
    idUser INT NOT NULL,
    dataCurtida TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (idPost) REFERENCES post(idPost) ON DELETE CASCADE,
    FOREIGN KEY (idUser) REFERENCES user(idUser) ON DELETE CASCADE,
    UNIQUE KEY unique_curtida (idPost, idUser)
);

CREATE TABLE reposts (
    idRepost INT PRIMARY KEY AUTO_INCREMENT,
    idPostOriginal INT NOT NULL,
    idUser INT NOT NULL,
    dataRepost TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (idPostOriginal) REFERENCES post(idPost) ON DELETE CASCADE,
    FOREIGN KEY (idUser) REFERENCES user(idUser) ON DELETE CASCADE,
    UNIQUE KEY unique_repost (idPostOriginal, idUser)
);

-- CORREÇÕES APLICADAS:
-- INSERT INTO user (nome, username, senha) VALUES ("teste", "teste", "teste");

alter TABLE user 
add ativo BOOLEAN not null DEFAULT 1;

alter table post modify titulo VARCHAR(150) NOT NULL;