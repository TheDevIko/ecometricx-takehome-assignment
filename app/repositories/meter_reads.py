from app import db


def ingest(meter_reads, ingestion_run_id, customer_id, status, reads_ingested, missing_intervals, negative_reads):

	reads_query = """
		INSERT INTO meter_reads (
			meter_id,
			interval_start,
			kwh,
			revision
		)
		VALUES (%s, %s, %s, %s)
		ON CONFLICT (meter_id, interval_start)
		DO UPDATE SET
			kwh = EXCLUDED.kwh,
			revision = EXCLUDED.revision
		WHERE EXCLUDED.revision > meter_reads.revision
	"""

	status_query = """
		INSERT INTO meter_reads_ingestion_status (
			ingestion_run_id,
			customer_id,
			status,
			reads_ingested,
			missing_intervals,
			negative_reads,
			error_message
		)
		VALUES (%s, %s, %s, %s, %s, %s, %s)
		ON CONFLICT (ingestion_run_id, customer_id)
		DO UPDATE SET
			status = EXCLUDED.status,
			reads_ingested = EXCLUDED.reads_ingested,
			missing_intervals = EXCLUDED.missing_intervals,
			error_message = EXCLUDED.error_message
	"""

	with db.connect() as conn:
		with conn.cursor() as cursor:

			cursor.executemany(
				query=reads_query,
				params_seq=meter_reads
			)

			cursor.execute(
				query=status_query,
				params=(
					ingestion_run_id,
					customer_id,
					status,
					reads_ingested,
					missing_intervals,
					negative_reads,
					None
				)
			)

def mark_failed_ingestion(ingestion_run_id, customer_id, missing_intervals, error_message):
	
	status_query = """
		INSERT INTO meter_reads_ingestion_status (
			ingestion_run_id,
			customer_id,
			status,
			missing_intervals,
			error_message
		)
		VALUES (%s, %s, 'failed', %s, %s)
		ON CONFLICT (ingestion_run_id, customer_id)
		DO UPDATE SET
			status = EXCLUDED.status,
			reads_ingested = EXCLUDED.reads_ingested,
			missing_intervals = EXCLUDED.missing_intervals,
			error_message = EXCLUDED.error_message
	"""

	with db.connect() as conn:
		with conn.cursor() as cursor:
			cursor.execute(
				query=status_query,
				params=(
					ingestion_run_id,
					customer_id,
					missing_intervals,
					error_message,
				)
			)


def get_completed(ingestion_run_id):
	
	query = """
		SELECT customer_id
		FROM meter_reads_ingestion_status
		WHERE ingestion_run_id = %s AND status = 'completed'
	"""

	with db.connect() as conn:
		with conn.cursor() as cursor:
			cursor.execute(query, (ingestion_run_id,))
			return {row[0] for row in cursor.fetchall()}


def get_failures(ingestion_run_id, limit=10):
  query = """
    SELECT customer_id, error_message
    FROM meter_reads_ingestion_status
    WHERE ingestion_run_id = %s AND status = 'failed'
    ORDER BY customer_id
    LIMIT %s
  """

  with db.connect() as conn:
    with conn.cursor() as cursor:
      cursor.execute(query, (ingestion_run_id, limit))
      return cursor.fetchall()


def get_worst_gaps(ingestion_run_id, limit=5):
  query = """
    SELECT customer_id, missing_intervals
    FROM meter_reads_ingestion_status
    WHERE ingestion_run_id = %s AND status = 'completed' AND missing_intervals > 0
    ORDER BY missing_intervals DESC, customer_id
    LIMIT %s
  """

  with db.connect() as conn:
    with conn.cursor() as cursor:
      cursor.execute(query, (ingestion_run_id, limit))
      return cursor.fetchall()
