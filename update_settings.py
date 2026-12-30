from database import get_connection, init_database

init_database()
conn = get_connection()
cursor = conn.cursor()

updates = {
    'lab_name': 'SAHIL CLINICAL LABORATORY',
    'tagline': 'HCC # 06210',
    'address': 'Saidu Sharif Road Amankot Mingora Swat',
    'phone': '03439123499',
    'footer_note': ''
}

for k, v in updates.items():
    cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (k, v))

conn.commit()
conn.close()
print("Settings updated successfully!")
