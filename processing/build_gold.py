
from pyspark.sql import functions as F

from processing.spark_session import get_spark_session


def build_gold_layer():

    spark = get_spark_session()

    # Step 1: Read previously processed datasets
    resource_df = spark.read.parquet(
        "data/processed/resource_cost_performance"
    )

    ai_df = spark.read.parquet(
        "data/processed/ai_cost_summary"
    )

    # Step 2: Prepare infrastructure Gold dataset
    infrastructure_gold = (
        resource_df
        .filter(F.col("service") == "EC2")
        .withColumn("currency", F.lit("USD"))
    )

    # Step 3: Prepare AI application-level summary
    application_gold = (
        ai_df
        .groupBy("application")
        .agg(
            F.sum("total_input_tokens").alias("total_input_tokens"),
            F.sum("total_output_tokens").alias("total_output_tokens"),
            F.sum("total_tokens").alias("total_tokens"),
            F.sum("total_estimated_cost").alias("total_estimated_cost"),
            F.sum("total_requests").alias("total_requests"),
            F.sum("total_retries").alias("total_retries")
        )
        .withColumn("currency", F.lit("USD"))
    )

    # Step 4: Build cloud cost overview
    infrastructure_cost = (
        infrastructure_gold
        .agg(F.sum("total_cost").alias("total_cost"))
        .withColumn("cost_category", F.lit("Infrastructure"))
        .withColumn("currency", F.lit("USD"))
        .select("cost_category", "total_cost", "currency")
    )

    ai_cost = (
        ai_df
        .agg(F.sum("total_estimated_cost").alias("total_cost"))
        .withColumn("cost_category", F.lit("AI"))
        .withColumn("currency", F.lit("USD"))
        .select("cost_category", "total_cost", "currency")
    )

    cloud_overview = infrastructure_cost.unionByName(ai_cost)

    # Step 5: Save Gold datasets
    infrastructure_gold.write.mode("overwrite").parquet(
        "data/processed/gold/infrastructure"
    )

    ai_df.write.mode("overwrite").parquet(
        "data/processed/gold/ai_usage"
    )

    application_gold.write.mode("overwrite").parquet(
        "data/processed/gold/application_summary"
    )

    cloud_overview.write.mode("overwrite").parquet(
        "data/processed/gold/cloud_cost_overview"
    )

    print("\n===== INFRASTRUCTURE GOLD =====")
    infrastructure_gold.show(truncate=False)

    print("\n===== APPLICATION GOLD =====")
    application_gold.show(truncate=False)

    print("\n===== CLOUD COST OVERVIEW =====")
    cloud_overview.show(truncate=False)

    print("\nGold Layer created successfully!")


if __name__ == "__main__":
    build_gold_layer()
