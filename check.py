cursor = mysql.connection.cursor()
cursor.execute("SELECT DATABASE()")
print(cursor.fetchone())
cursor.close()
