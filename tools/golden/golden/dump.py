"""Temporary adapter for reading pages from a PostgreSQL custom-format dump."""

import secrets
import subprocess
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import psycopg

from golden.compare import Page

DATABASE_IMAGE = 'pgvector/pgvector:pg16'


def _docker(*arguments: str) -> str:
  return subprocess.run(['docker', *arguments], check=True, capture_output=True, text=True).stdout.strip()


@contextmanager
def restored(dump: Path) -> Iterator[psycopg.Connection]:
  password, name = secrets.token_hex(16), f'p82b-compare-{secrets.token_hex(4)}'
  _docker(
    'run', '-d', '--rm', '--name', name, '--tmpfs', '/var/lib/postgresql/data',
    '-e', 'POSTGRES_USER=app', '-e', 'POSTGRES_DB=app', '-e', f'POSTGRES_PASSWORD={password}',
    '-v', f'{dump.resolve().parent}:/dumps:ro', '-p', '127.0.0.1::5432', DATABASE_IMAGE,
  )
  try:
    deadline = time.monotonic() + 60
    while subprocess.run(
      ['docker', 'exec', name, 'pg_isready', '-h', '127.0.0.1', '-U', 'app'], capture_output=True
    ).returncode:
      if time.monotonic() > deadline:
        raise RuntimeError('the throwaway database did not start')
      time.sleep(0.5)
    _docker('exec', name, 'pg_restore', '--no-owner', '--no-acl', '-U', 'app', '-d', 'app', f'/dumps/{dump.name}')
    host, port = _docker('port', name, '5432/tcp').splitlines()[0].rsplit(':', 1)
    with psycopg.connect(host=host, port=port, user='app', password=password, dbname='app') as conn:
      yield conn
  finally:
    subprocess.run(['docker', 'rm', '-f', name], capture_output=True, check=False)


def read_pages(dump: Path, project: str | None) -> list[Page]:
  with restored(dump) as conn:
    names = [name for (name,) in conn.execute('SELECT name FROM project ORDER BY name')]
    if project is None and len(names) == 1:
      project = names[0]
    if project not in names:
      raise ValueError(f'name the project with --project; the dump holds: {", ".join(names) or "none"}')
    rows = conn.execute(
      'SELECT f.content_hash, p.file_page_index, p.classification, f.id, f.page_count '
      'FROM page p JOIN file f ON f.id = p.file_id JOIN project pr ON pr.id = p.project_id '
      'WHERE pr.name = %s AND f.content_hash IS NOT NULL', (project,),
    )
    return [Page(file_hash, index, classification, None, file_id=str(file_id), file_page_count=page_count)
            for file_hash, index, classification, file_id, page_count in rows]
