import json
import os
import sqlite3
from datetime import datetime


class SqliteMemory:
    """Classe mère des mémoires SQLite : elle ne s'utilise pas directement.

    Elle sait ouvrir la base, lire, écrire, et garder un objet complet en JSON.
    Chaque classe fille décrit ses propres tables (create_tables) et ses propres méthodes.
    """

    def __init__(self, database_path):

        if type(self) is SqliteMemory:
            raise TypeError("SqliteMemory est une classe mère : crée plutôt une de ses classes filles.")

        self.database_path = database_path
        os.makedirs(os.path.dirname(self.database_path), exist_ok=True)
        self.create_tables()


    def create_tables(self):
        raise NotImplementedError("La classe fille doit créer ses tables.")


    def create_table(self, table, columns):
        self.write(sql=f"CREATE TABLE IF NOT EXISTS {table} ({columns})")


    def create_json_table(self, table, key_column):
        """Crée une table qui garde un objet complet en JSON (clé, données, date de mise à jour)."""

        self.create_table(table=table, columns=f"{key_column} TEXT PRIMARY KEY, data TEXT NOT NULL, updated_at TEXT NOT NULL")


    @staticmethod
    def now():
        return datetime.now().isoformat(timespec="seconds")


    def write(self, sql, parameters=()):
        """Exécute une écriture et renvoie le nombre de lignes touchées."""

        connection = sqlite3.connect(self.database_path)
        cursor = connection.execute(sql, parameters)
        connection.commit()
        changed_rows = cursor.rowcount
        connection.close()

        return changed_rows


    def write_many(self, sql, parameters_list):

        connection = sqlite3.connect(self.database_path)
        connection.executemany(sql, parameters_list)
        connection.commit()
        connection.close()


    def read(self, sql, parameters=()):
        """Exécute une lecture et renvoie toutes les lignes."""

        connection = sqlite3.connect(self.database_path)
        rows = connection.execute(sql, parameters).fetchall()
        connection.close()

        return rows


    def read_one(self, sql, parameters=()):

        rows = self.read(sql=sql, parameters=parameters)

        return rows[0] if rows else None


    def save_json(self, table, key_column, key, data):
        """Garde un objet en JSON dans une table (clé, données, date de mise à jour)."""

        self.write(
            sql=f"INSERT OR REPLACE INTO {table} ({key_column}, data, updated_at) VALUES (?, ?, ?)",
            parameters=(key, json.dumps(data, ensure_ascii=False), self.now()),
        )


    def load_all_json(self, table, key_column):

        rows = self.read(sql=f"SELECT {key_column}, data FROM {table} ORDER BY updated_at")

        return {key: json.loads(data) for key, data in rows}


    def delete_by_key(self, table, key_column, key):
        return self.write(sql=f"DELETE FROM {table} WHERE {key_column} = ?", parameters=(key,)) > 0