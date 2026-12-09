"""Optional Apache Airflow DAG to rebuild the ChromaDB RAG vector index."""
from datetime import datetime
from airflow import DAG
from airflow.operators.python import PythonOperator


def refresh_rag():
    from f1_agent.rag import build_index

    print(build_index())


with DAG(
    dag_id="f1_rag_index_refresh",
    start_date=datetime(2024, 1, 1),
    schedule=None,
    catchup=False,
    tags=["f1", "rag", "chromadb"],
) as dag:
    rag = PythonOperator(task_id="rebuild_chroma_index", python_callable=refresh_rag)
