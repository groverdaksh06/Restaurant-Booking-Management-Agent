from langchain.tools import tool
import psycopg2
from psycopg2.extras import RealDictCursor

@tool
def query_executer_tool(query:str,operation:str)->dict:
    """this tool executes the given postgre sql query on the database and returns the result"""
    CONN_STR = "postgresql://neondb_owner:npg_Nj0cwhn6moLu@ep-autumn-mountain-adw3xjkc-pooler.c-2.us-east-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"

    try:
        with psycopg2.connect(CONN_STR) as conn:
            with conn.cursor(cursor_factory=RealDictCursor if operation=="select" else None) as cur:
                cur.execute(query)
                if operation=="select":
                    return {'retrieved_data':cur.fetchall(),'status':'select operation successful'}
                conn.commit()
                return{'status':f'{operation} operation successful'}
    except Exception as e:
        print("Database Error:", e)
        return {'Error':str(e)}
    
    
mytools = [query_executer_tool]