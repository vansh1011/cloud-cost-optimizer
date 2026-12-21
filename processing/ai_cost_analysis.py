
from pyspark.sql import functions as F

from processing.read_data import load_datasets
from processing.clean_data import clean_ai_usage_data
from processing.model_pricing import MODEL_PRICING


def calculate_ai_costs():

    # Step 1: Load and clean AI usage data
    _, _, ai_df = load_datasets()

    ai_df = clean_ai_usage_data(ai_df)

    # Step 2: Create a Spark DataFrame from our pricing configuration
    spark = ai_df.sparkSession

    pricing_df = spark.createDataFrame(MODEL_PRICING)

    # Step 3: Attach model pricing to usage records
    ai_df = ai_df.join(
        pricing_df,
        on="model",
        how="left"
    )

    # Step 4: Calculate token consumption
    ai_df = ai_df.withColumn(
        "total_tokens",
        F.col("input_tokens") + F.col("output_tokens")
    )

    # Step 5: Calculate input and output costs
    ai_df = ai_df.withColumn(
        "input_cost",
        F.col("input_tokens") *
        F.col("input_price_per_million") / 1_000_000
    )

    ai_df = ai_df.withColumn(
        "output_cost",
        F.col("output_tokens") *
        F.col("output_price_per_million") / 1_000_000
    )

    # Step 6: Calculate total estimated cost
    ai_df = ai_df.withColumn(
        "estimated_cost",
        F.col("input_cost") + F.col("output_cost")
    )

    # Identify models without configured pricing
    ai_df = ai_df.withColumn(
        "pricing_available",
        F.col("input_price_per_million").isNotNull()
    )

    # Step 7: Summarize by application and model
    summary_df = (
        ai_df
        .groupBy("application", "model")
        .agg(
            F.sum("input_tokens").alias("total_input_tokens"),
            F.sum("output_tokens").alias("total_output_tokens"),
            F.sum("total_tokens").alias("total_tokens"),
            F.sum("estimated_cost").alias("total_estimated_cost"),
            F.count("*").alias("total_requests"),
            F.sum("retry_count").alias("total_retries"),
            F.avg("latency_ms").alias("avg_latency_ms")
        )
    )

    return ai_df, summary_df


if __name__ == "__main__":

    detail_df, summary_df = calculate_ai_costs()

    print("\n===== AI REQUEST COSTS =====")
    detail_df.show(truncate=False)

    print("\n===== APPLICATION MODEL SUMMARY =====")
    summary_df.show(truncate=False)

    # Save detailed and summarized datasets
    detail_df.write \
        .mode("overwrite") \
        .parquet("data/processed/ai_usage_costs")

    summary_df.write \
        .mode("overwrite") \
        .parquet("data/processed/ai_cost_summary")

    print("\nAI cost datasets saved successfully!")
