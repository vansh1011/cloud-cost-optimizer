
from pyspark.sql import SparkSession


def get_spark_session():

    spark = (
    SparkSession.builder
        .appName("CloudCostOptimizer")
        .master("local[*]")
        .config("spark.sql.shuffle.partitions", "4")
        .config(
            "spark.hadoop.fs.file.impl",
            "org.apache.hadoop.fs.RawLocalFileSystem"
        )
        .getOrCreate()
)

    return spark
