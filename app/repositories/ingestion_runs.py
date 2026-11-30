from app import db


def generate(date):

  query = """
    INSERT INTO ingestion_runs (
      ingestion_date
    ) 
    VALUES (%s) 
    ON CONFLICT (ingestion_date) DO UPDATE 
    SET status = 'running' 
    RETURNING id
  """

  with db.connect() as conn:
    with conn.cursor() as cursor:
      cursor.execute(
        query=query,
        params=(date,)
      )

      return cursor.fetchone()[0] # type: ignore

def update(id, status):

  query = """
    UPDATE ingestion_runs SET status = %s WHERE id = %s
  """

  with db.connect() as conn:
    with conn.cursor() as cursor:
      cursor.execute(
        query=query,
        params=(
          status, 
          id
        )
      )

def get_run_id(date):

  query = """
    SELECT id
    FROM ingestion_runs 
    WHERE ingestion_date = %s
  """

  with db.connect() as conn:
    with conn.cursor() as cursor:
      cursor.execute(
        query=query,
        params=(date,)
      )

      return cursor.fetchone()[0] # type: ignore

def get_run_status(date):

  query = """
    SELECT status FROM ingestion_runs WHERE ingestion_date = %s
  """

  with db.connect() as conn:
    with conn.cursor() as cursor:
      cursor.execute(
        query=query,
        params=(date,)
      )

      return cursor.fetchone()[0] # type: ignore

def get_ingest_count(date, status):

  query = """
		SELECT COUNT(mris.status) 
		FROM meter_reads_ingestion_status mris
		JOIN ingestion_runs ir 
			ON ir.id = mris.ingestion_run_id
		WHERE 
      ir.ingestion_date = %s AND
      mris.status = %s
  """

  with db.connect() as conn:
    with conn.cursor() as cursor:
      cursor.execute(
        query=query,
        params=(
          date,
          status
        )
      )

      return cursor.fetchone()[0] # type: ignore

def get_missing_interval_count(date):

  query = """
    SELECT 
      COALESCE(SUM(mris.missing_intervals) FILTER (WHERE mris.status = 'completed'), 0)
    FROM meter_reads_ingestion_status mris
    JOIN ingestion_runs ir 
      ON ir.id = mris.ingestion_run_id
    WHERE ir.ingestion_date = %s
  """

  with db.connect() as conn:
    with conn.cursor() as cursor:
      cursor.execute(
        query=query,
        params=(date,)
      )

      return cursor.fetchone()[0] # type: ignore


def get_negative_reads_count(date):

  query = """
    SELECT SUM(mris.negative_reads) 
    FROM meter_reads_ingestion_status mris
    JOIN ingestion_runs ir 
      ON ir.id = mris.ingestion_run_id
    WHERE ir.ingestion_date = %s
  """

  with db.connect() as conn:
    with conn.cursor() as cursor:
      cursor.execute(
        query=query,
        params=(date,)
      )

      return cursor.fetchone()[0] # type: ignore


def get_summary(date):
  query = """
    SELECT
      ir.status,
      COUNT(*) FILTER (WHERE mris.status = 'completed'),
      COUNT(*) FILTER (WHERE mris.status = 'failed'),
      COALESCE(SUM(mris.missing_intervals) FILTER (WHERE mris.status = 'completed'), 0)
    FROM ingestion_runs ir
    LEFT JOIN meter_reads_ingestion_status mris ON mris.ingestion_run_id = ir.id
    WHERE ir.ingestion_date = %s
    GROUP BY ir.id, ir.status
  """

  with db.connect() as conn:
    with conn.cursor() as cursor:
      cursor.execute(query, (date,))
      row = cursor.fetchone()

  if row is None:                       # no run exists for this date
    return None

  status, ingested, failed, missing = row

  return {
    "status": status,
    "ingested": ingested,
    "failed": failed,
    "missing": int(missing),
  }