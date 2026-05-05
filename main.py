import json
from sqlalchemy import create_engine,inspect
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama
from langchain_core.output_parsers import StrOutputParser
from databricks import sql

def extract_schema(SERVER_HOSTNAME,HTTP_PATH,ACCESS_TOKEN):
    engine = create_engine(f'databricks://token:{ACCESS_TOKEN}@{SERVER_HOSTNAME}?http_path={HTTP_PATH}&catalog=workspace&schema=default')
    inspector = inspect(engine)
    schema = {}

    for table_name in inspector.get_table_names():
        if table_name in ['credit_bureau_data','customers','enquiries','loan_tradelines']:
            columns = inspector.get_columns(table_name)
            schema[table_name] = [col['name'] for col in columns]
            
    return json.dumps(schema)

def sql_query_generator(schema,prompt):
    parser = StrOutputParser()
    SYSTEM_PROMPT = '''you are expert SQL generator.Given a database schma and user prompt,generate a valid sql sql query for databricks that answers the prompt.
    Only use the tables and columns provided in the schema . Ensure the sql syntax is correct and avoid using any unsupported features and avoid extra spaces and markdowns. Output onl the sql spark as your response will be directly used to query data from databrick database.No preamble please '''

    prompt_template = ChatPromptTemplate.from_messages([
        {
            'role': 'system','content':SYSTEM_PROMPT
        },{
            'role':'user','content':'schema:{schema}\n\n user prompt:{prompt}'
        }
    ]
    )
    ollama = ChatOllama(model='gemma4:31b-cloud',base_url="http://127.0.0.1:11434")
    
    chain = prompt_template | ollama | parser
    
    res = chain.invoke({'schema':schema,'prompt':prompt})   
    return res

def execute_query(SERVER_HOSTNAME,HTTP_PATH,ACCESS_TOKEN,query):
    schema = extract_schema(SERVER_HOSTNAME,HTTP_PATH,ACCESS_TOKEN)
    sql_query = sql_query_generator(schema,query)

    conn = sql.connect(server_hostname=SERVER_HOSTNAME,http_path=HTTP_PATH,access_token=ACCESS_TOKEN)
    cursor = conn.cursor()  
    cursor.execute(sql_query)
    results = cursor.fetchall_arrow()
    ollama = ChatOllama(model='gemma4:31b-cloud',base_url="http://127.0.0.1:11434")
    
    res = ollama.invoke(f"User query: {query}\n\n SQL Query: {sql_query}\n\n Results: {results.to_pandas()}\n\n Generate a concise summary of the results in 2-3 sentences and show results in Tabular format")
    conn.close()
    return res.content