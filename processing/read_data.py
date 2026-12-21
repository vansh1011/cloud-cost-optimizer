
from processing.spark_session import get_spark_session


def load_datasets():

    spark = get_spark_session()

    cur_df = (
        spark.read
        .option("header", True)
        .option("inferSchema", True)
        .csv("data/raw/cur/cur_data.csv")
    )

    telemetry_df = (
        spark.read
        .option("header", True)
        .option("inferSchema", True)
        .csv("data/raw/telemetry/telemetry.csv")
    )

    ai_usage_df = (
        spark.read
        .option("header", True)
        .option("inferSchema", True)
        .csv("data/raw/ai_usage/ai_usage.csv")
    )

    return cur_df, telemetry_df, ai_usage_df


if __name__ == "__main__":

    cur, telemetry, ai_usage = load_datasets()

    print("\n========== CUR DATA ==========")
    cur.show()

    print("\n========== TELEMETRY DATA ==========")
    telemetry.show()

    print("\n========== AI USAGE DATA ==========")
    ai_usage.show()
