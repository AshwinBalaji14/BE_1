import time
from airflow.sdk import dag, task
from airflow.providers.standard.operators.bash import BashOperator
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.jobs import RunLifeCycleState, RunResultState
from dotenv import load_dotenv
import os



load_dotenv()
@dag
def orchestrate():

    @task
    def ingest_cdc():
        ws = WorkspaceClient(
        host=os.getenv("DATABRICKS_HOST"),
        token=os.getenv("DATABRICKS_TOKEN")
        )

        job_trigger = ws.jobs.run_now(job_id=os.getenv("CDC_DATABRICKS_JOB_ID"))

        while True:

            job_run = ws.jobs.get_run(job_trigger.run_id)

            if job_run.state.life_cycle_state in [RunLifeCycleState.TERMINATED, RunLifeCycleState.SKIPPED, RunLifeCycleState.INTERNAL_ERROR]:
                if job_run.state.result_state == RunResultState.SUCCESS:
                    print("Job completed successfully!")
                    break 
                else:
                    raise Exception(f"Job failed with state: {job_run.state.result_state}")
                    
            time.sleep(5)  # Wait for 5 seconds before checking the job status again
        
        return "CDC Ingestion Completed"
    
    @task.bash
    def clean_target():
        return "rm -rf /opt/airflow/DBT_BE_1/target && rm -rf /opt/airflow/DBT_BE_1/logs"

    @task.bash
    def source_freshness():
        # Manually set the working directory using the 'cd' command before running the dbt command
        return "cd /opt/airflow/DBT_BE_1 && dbt source freshness"


    silver_technical = BashOperator(
        task_id='silver_technical',
        cwd='/opt/airflow/DBT_BE_1',
        bash_command='dbt run --select silver_t'
    )

    silver_technical_tests = BashOperator(
        task_id='silver_technical_tests',
        cwd='/opt/airflow/DBT_BE_1',
        bash_command='dbt test --select silver_t'
    )

    silver_business = BashOperator(
            task_id='silver_business',
            cwd='/opt/airflow/DBT_BE_1',
            bash_command='dbt run --select silver_b'
        )

    silver_business_tests = BashOperator(
        task_id='silver_business_tests',
        cwd='/opt/airflow/DBT_BE_1',
        bash_command='dbt test --select silver_b'
    )

    gold_ephermeral = BashOperator(
        task_id='gold_ephermeral',
        cwd='/opt/airflow/DBT_BE_1',
        bash_command='dbt run --select gold.ephermeral'
    )

    gold_dimensions = BashOperator(
        task_id='gold_dimensions',
        cwd='/opt/airflow/DBT_BE_1',
        bash_command='dbt snapshot'
    )

    gold_facts = BashOperator(
        task_id='gold_facts',
        cwd='/opt/airflow/DBT_BE_1',
        bash_command='dbt run --select gold.fact'
    )
# ingest_cdc()
    ingest_cdc() >> clean_target() >> source_freshness() >> silver_technical >> silver_technical_tests  >> silver_business >> silver_business_tests >> gold_ephermeral >> gold_dimensions >> gold_facts

orchestrate_dag = orchestrate()