create database readmunity character set utf8mb4 collate utf8mb4_unicode_ci;
use readmunity;
select current_user();
create table usuarios(
	id_usuario INT AUTO_INCREMENT PRIMARY KEY,
    nombre_usuario VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    description TEXT,
    imagen_perfil VARCHAR(255)
);
DESCRIBE usuarios;
create table clubes (
	id_club INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    descripcion TEXT,
    tematica VARCHAR(100) NOT NULL, 
    id_creador INT NOT NULL,
    FOREIGN KEY (id_creador) REFERENCES usuarios(id_usuario)
);
DESCRIBE clubes;
SHOW CREATE TABLE clubes;
create table solicitudes(
	id_solicitud INT AUTO_INCREMENT PRIMARY KEY,
    id_usuario INT NOT NULL,
    id_club INT NOT NULL, 
    estado ENUM('pendiente', 'aceptada', 'rechazada') NOT NULL DEFAULT 'pendiente',
    fecha_solicitud TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario),
    FOREIGN KEY (id_club) REFERENCES clubes(id_club),
    UNIQUE (id_usuario, id_club)
);
create table miembros(
	id_miembro INT AUTO_INCREMENT PRIMARY KEY,
    id_usuario INT NOT NULL,
    id_club INT NOT NULL,
    fecha_union TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario),
    FOREIGN KEY (id_club) REFERENCES clubes(id_club),
    UNIQUE (id_usuario, id_club)
);
show tables;
select
	table_name,
    column_name,
    constraint_name,
    referenced_table_name,
    referenced_column_name
from information_schema.key_column_usage where table_schema = 'readmunity' and referenced_table_name is not null;
insert into usuarios (
	nombre_usuario,
    email,
    password,
    description
)
values (
	'lectora_prueba',
    'lectora@readmunity.com',
    'hash_de_prueba_no_valido',
    'Me encanta la fantasía y la literatura romántica.'
);
describe usuarios;
select * from usuarios;
select id_usuario, nombre_usuario from usuarios;
insert into clubes (
	nombre, 
    descripcion,
    tematica,
    id_creador
)
values (
	'Lecturas fantásticas',
    'Un club para compartir historias de fantasía',
    'Fantasía',
    1
);
select * from clubes;
insert into usuarios (
	nombre_usuario,
    email,
    password,
    description
)
values (
	'aventurera',
    'aventurera@readmunity.com',
    'hash_de_prueba_no_valido',
    'Me gustan los libros de aventuras.'
);
select id_usuario, nombre_usuario from usuarios;
insert into solicitudes (
	id_usuario,
    id_club
)
values (
	2,
    1
);
select * from solicitudes;
update solicitudes set estado = 'aceptada' where id_usuario = 2 and id_club = 1;
select *from solicitudes
INSERT INTO miembros (
	id_usuario,
    id_club
)
values (
	2,
    1
);
select *from miembros;
select usuarios.nombre_usuario, clubes.nombre as club, miembros.fecha_union from miembros inner join usuarios on miembros.id_usuario = usuarios.id_usuario inner join clubes on miembros.id_club = clubes.id_club;