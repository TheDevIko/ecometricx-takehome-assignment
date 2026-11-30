from app import db


"""
  Cannot Insert Duplicates
"""
def ingest(customers):

  query = """
    INSERT INTO customers (
      customer_id,
      meter_id,
      city,
      state,
      latitude,
      longitude,
      timezone
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (customer_id)
    DO UPDATE SET
      meter_id = EXCLUDED.meter_id,
      city = EXCLUDED.city,
      state = EXCLUDED.state,
      latitude = EXCLUDED.latitude,
      longitude = EXCLUDED.longitude,
      timezone = EXCLUDED.timezone
  """

  with db.connect() as conn:
    with conn.cursor() as cursor:

      cursor.executemany(
        query=query,
        params_seq=customers                    
      )

        

def get_customer(customer_id):

  query = """
    SELECT customer_id, meter_id, city, state, latitude, longitude, timezone
    FROM customers
    WHERE customer_id = %s
  """

  with db.connect() as conn:
    with conn.cursor() as cursor:
      cursor.execute(
        query=query,
        params=(customer_id,)
      )

      return cursor.fetchone()


def has_customer(customer_id):

  query = """
    SELECT EXISTS (
      SELECT 1
      FROM customers
      WHERE customer_id = %s
    )
  """

  with db.connect() as conn:
    with conn.cursor() as cursor:
      cursor.execute(
        query=query,
        params=(customer_id,)
      )

      return cursor.fetchone()[0] # type: ignore


def get_ids_and_coords():

  query = """
    SELECT customer_id, latitude, longitude
    FROM customers
    ORDER BY customer_id
  """

  with db.connect() as conn:
    with conn.cursor() as cursor:
      cursor.execute(
        query=query
      )

      return cursor.fetchall()