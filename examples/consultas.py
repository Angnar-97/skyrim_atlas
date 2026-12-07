"""Lectura de la entrega con la biblioteca estándar de Python."""
from pathlib import Path
import sqlite3

root=Path(__file__).resolve().parents[1]
path=root/'atlas_skyrim.sqlite'
if not path.exists():path=root/'data/candidato_kaggle/atlas_skyrim.sqlite'
with sqlite3.connect(f'file:{path.as_posix()}?mode=ro',uri=True) as db:
    db.row_factory=sqlite3.Row
    for row in db.execute('SELECT fuente_id,ambito,count(*) AS paginas FROM entidades GROUP BY 1,2'):
        print(dict(row))
    for row in db.execute("SELECT nombre,raza,nivel,base_id FROM fichas_personajes WHERE fuente_id='fandom_es' ORDER BY nombre LIMIT 5"):
        print(dict(row))
