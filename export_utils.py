import pandas as pd
import os
from database import db

def exportar_para_excel_ou_csv(modelo, formato='csv', filename='exportacao'):
    # Garante que a pasta static existe para guardar os ficheiros
    if not os.path.exists('static'):
        os.makedirs('static')
        
    query = db.session.query(modelo)
    df = pd.read_sql(query.statement, db.engine)
    
    if formato == 'excel':
        filepath = f"static/{filename}.xlsx"
        df.to_excel(filepath, index=False)
    else:
        filepath = f"static/{filename}.csv"
        df.to_csv(filepath, index=False)
        
    return filepath
    