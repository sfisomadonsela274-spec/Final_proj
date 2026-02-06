# Code for ETL operations on Largest Banks data
import requests
from bs4 import BeautifulSoup
import pandas as pd
import sqlite3
from datetime import datetime

# Logging
log_file = "code_log.txt"

def log_progress(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"{timestamp} : {message}"
    
    with open(log_file, "a") as f:
        f.write(log_entry + "\n")
    
    print(log_entry)

def extract():
    """Extract bank data from Wikipedia."""
    log_progress("Extracting data")
    
    url = "https://web.archive.org/web/20230908091635/https://en.wikipedia.org/wiki/List_of_largest_banks"
    response = requests.get(url)
    soup = BeautifulSoup(response.text, "html.parser")
    
    # Find and extract table data
    table = soup.find("table", {"class": "wikitable"})
    data = []
    
    for row in table.find_all("tr")[1:]:
        cols = row.find_all("td")
        if cols:
            name = cols[1].text.strip()
            market_cap = cols[2].text.strip().replace("$", "").replace(",", "")
            
            try:
                market_cap = float(market_cap)
                data.append([name, market_cap])
            except:
                continue
    
    df = pd.DataFrame(data, columns=["Bank Name", "Market Cap (US$ Billion)"])
    log_progress(f"Extracted {len(df)} banks")
    return df

def transform(df):
    """Convert market cap to other currencies."""
    log_progress("Transforming data")
    
    # Exchange rates
    rates = {"GBP": 0.8, "EUR": 0.93, "INR": 82.95}
    
    df["MC_GBP_Billion"] = round(df["Market Cap (US$ Billion)"] * rates["GBP"], 2)
    df["MC_EUR_Billion"] = round(df["Market Cap (US$ Billion)"] * rates["EUR"], 2)
    df["MC_INR_Billion"] = round(df["Market Cap (US$ Billion)"] * rates["INR"], 2)
    
    return df

def load_to_csv(df):
    """Save to CSV file."""
    df.to_csv("Largest_banks.csv", index=False)
    log_progress("Saved to Largest_banks.csv")

def load_to_db(df, connection, table_name):
    """Load dataframe to database table."""
    log_progress(f"Loading to {table_name} table")
    df.to_sql(table_name, connection, if_exists="replace", index=False)

def run_query(query_statement, connection):
    """Run SQL query and print statement with output."""
    log_progress(f"Running query: {query_statement}")
    
    result = pd.read_sql_query(query_statement, connection)
    
    print(f"\nQuery: {query_statement}")
    print(result.to_string(index=False))
    print()
    
    return result

# Main ETL Process
log_progress("ETL Process Started")

# 1. Extract
df = extract()

# 2. Transform  
df = transform(df)

# 3. Load to CSV
load_to_csv(df)

# 4. Load to Database
conn = sqlite3.connect("Banks.db")
load_to_db(df, conn, "Largest_banks")

# 5. Run the 3 required queries
log_progress("Executing queries")

# Query 1: Print the contents of the entire table
query1 = "SELECT * FROM Largest_banks"
run_query(query1, conn)

# Query 2: Print the average market capitalization of all the banks in Billion GBP
query2 = "SELECT AVG(MC_GBP_Billion) FROM Largest_banks"
run_query(query2, conn)

# Query 3: Print only the names of the top 5 banks
query3 = "SELECT `Bank Name` FROM Largest_banks LIMIT 5"
run_query(query3, conn)

# Close connection
conn.close()
log_progress("ETL Process Completed")
