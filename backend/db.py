"""Persistencia SQLite (stdlib) — historial de consultas de la API.

Sin dependencias nuevas: solo `sqlite3` de la biblioteca estándar.
DB en `data/agroia.db` (ignorado por git, ver .gitignore).

Tabla `consultas(id, modulo, entrada_json, salida_json, created_at)`.
Las funciones nunca lanzan excepciones hacia la API: si la escritura
falla, se ignora en silencio para no romper la respuesta al usuario.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DB_PATH = BASE / "data" / "agroia.db"

_ESQUEMA = """
CREATE TABLE IF NOT EXISTS consultas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    modulo TEXT NOT NULL,
    entrada_json TEXT NOT NULL DEFAULT '{}',
    salida_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);
"""


def _conectar() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(DB_PATH), timeout=10)
    con.execute(_ESQUEMA)
    con.commit()
    return con


def _seguro(obj) -> str:
    try:
        return json.dumps(obj, ensure_ascii=False, default=str)
    except Exception:
        return "{}"


def log_consulta(modulo: str, entrada, salida) -> None:
    """Registra una consulta. Nunca lanza excepciones."""
    try:
        con = _conectar()
        try:
            con.execute(
                "INSERT INTO consultas (modulo, entrada_json, salida_json, created_at)"
                " VALUES (?, ?, ?, ?)",
                (modulo, _seguro(entrada), _seguro(salida),
                 datetime.now(timezone.utc).isoformat()),
            )
            con.commit()
        finally:
            con.close()
    except Exception:
        pass


def _parsear(raw: str):
    try:
        return json.loads(raw)
    except Exception:
        return raw


def ultimas(limite: int = 20) -> list[dict]:
    """Últimas `limite` consultas (más recientes primero)."""
    try:
        con = _conectar()
        try:
            filas = con.execute(
                "SELECT id, modulo, entrada_json, salida_json, created_at"
                " FROM consultas ORDER BY id DESC LIMIT ?",
                (max(1, min(int(limite), 100)),),
            ).fetchall()
        finally:
            con.close()
    except Exception:
        return []
    return [
        {"id": f[0], "modulo": f[1],
         "entrada": _parsear(f[2]), "salida": _parsear(f[3]),
         "created_at": f[4]}
        for f in filas
    ]


def contar() -> int:
    try:
        con = _conectar()
        try:
            return int(con.execute("SELECT COUNT(*) FROM consultas").fetchone()[0])
        finally:
            con.close()
    except Exception:
        return 0


def limpiar() -> int:
    """Borra todo el historial. Retorna filas eliminadas."""
    try:
        con = _conectar()
        try:
            cur = con.execute("DELETE FROM consultas")
            con.commit()
            return int(cur.rowcount or 0)
        finally:
            con.close()
    except Exception:
        return 0


def estado_db() -> dict:
    try:
        _conectar().close()
    except Exception:
        pass
    return {"ok": DB_PATH.exists(), "ruta": str(DB_PATH), "total": contar()}
