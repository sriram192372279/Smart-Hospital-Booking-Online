import mysql.connector

passwords = ['', 'root', 'password', '1234', '123456', 'admin']
for pw in passwords:
    try:
        conn = mysql.connector.connect(
            user='root',
            password=pw,
            host='localhost'
        )
        print(f"SUCCESS with password: '{pw}'")
        conn.close()
        break
    except Exception as e:
        print(f"FAILED with password: '{pw}' - {e}")
