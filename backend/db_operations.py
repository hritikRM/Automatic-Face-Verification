import mysql.connector
import yaml
import os



# Loading DB config from config.yaml
config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'config.yaml')
with open(config_path, "r") as file:
   cfg = yaml.safe_load(file)

db_cf = cfg['database']

def get_connection():
    return mysql.connector.connect(
        host=db_cf['host'],
        user=db_cf['user'],
        password=db_cf['password'],
        database=db_cf['database']
    )
def insert_user_record(name, email, contact, address, image_path, id_number, father_name, dob):
    conn = get_connection()
    cursor = conn.cursor()
    sql = """
        INSERT INTO ekyc_users 
        (name, email, contact, address, image_path, id_number, father_name, dob)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """
    values = (name, email, contact, address, image_path, id_number, father_name, dob)
    cursor.execute(sql, values)
    conn.commit()
    cursor.close()
    conn.close()

