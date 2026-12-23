from processing.spark_session import get_spark_session

from processing.input_normalization import (
    normalize_spark_columns,
    resolve_dataset_path,
)


def load_datasets():
    spark = get_spark_session()

    dataset_paths = {
        "cur": resolve_dataset_path("cur"),
        "telemetry": resolve_dataset_path("telemetry"),
        "ai_usage": resolve_dataset_path("ai_usage"),
    }

    dataframes = {}

    for dataset_type, file_path in dataset_paths.items():
        print(
            f"Loading {dataset_type} dataset from: {file_path.name}"
        )

        dataframe = (
            spark.read
            .option("header", True)
            .option("inferSchema", True)
            .option("mode", "FAILFAST")
            .csv(str(file_path))
        )

        dataframe = normalize_spark_columns(
            dataframe,
            dataset_type,
        )

        dataframes[dataset_type] = dataframe

    return (
        dataframes["cur"],
        dataframes["telemetry"],
        dataframes["ai_usage"],
    )


if __name__ == "__main__":
    cur, telemetry, ai_usage = load_datasets()

    print("\n========== CUR DATA ==========")
    cur.printSchema()
    cur.show(5, truncate=False)

    print("\n========== TELEMETRY DATA ==========")
    telemetry.printSchema()
    telemetry.show(5, truncate=False)

    print("\n========== AI USAGE DATA ==========")
    ai_usage.printSchema()
    ai_usage.show(5, truncate=False)