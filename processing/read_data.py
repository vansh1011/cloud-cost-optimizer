from processing.spark_session import get_spark_session
from processing.input_normalization import (
    normalize_spark_columns,
    resolve_dataset_path,
)

def load_datasets():
    spark = get_spark_session()
    loaded = {}

    for dataset_type in ("cur", "telemetry", "ai_usage"):
        path = resolve_dataset_path(dataset_type)
        print(f"Loading {dataset_type} dataset: {path.name}")

        dataframe = (
            spark.read
            .option("header", True)
            .option("inferSchema", True)
            .option("mode", "FAILFAST")
            .csv(str(path))
        )
        loaded[dataset_type] = normalize_spark_columns(
            dataframe,
            dataset_type,
        )

    return loaded["cur"], loaded["telemetry"], loaded["ai_usage"]

if __name__ == "__main__":
    cur, telemetry, ai_usage = load_datasets()

    print("\\n========== CUR DATA ==========")
    cur.printSchema()
    cur.show(5, truncate=False)

    print("\\n========== TELEMETRY DATA ==========")
    telemetry.printSchema()
    telemetry.show(5, truncate=False)

    print("\\n========== AI USAGE DATA ==========")
    ai_usage.printSchema()
    ai_usage.show(5, truncate=False)
