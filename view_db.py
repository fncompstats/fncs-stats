import sqlite3

def view_db():
    # Connect to the SQLite database
    conn = sqlite3.connect("data/fncs_data.db")
    cursor = conn.cursor()
    
    # List of tables to query
    tables = ["Players", "Tournaments", "Performances"]

    # Loop through each table and fetch its contents
    for table in tables:
        print(f"\nContents of {table}:")
        try:
            # Fetch all rows from the table
            cursor.execute(f"SELECT * FROM {table}")
            rows = cursor.fetchall()

            # Print column names
            cursor.execute(f"PRAGMA table_info({table})")
            columns = [col[1] for col in cursor.fetchall()]
            print(f"{' | '.join(columns)}")

            # Print rows
            if rows:
                for row in rows:
                    print(row)
            else:
                print("No data found.")

        except sqlite3.Error as e:
            print(f"Error accessing {table}: {e}")

    # Close the connection
    conn.close()

# Call the function to view the database
view_db()
