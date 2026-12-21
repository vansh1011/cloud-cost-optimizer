
from processing.read_data import load_datasets


def clean_cur_data(df):

    # Remove duplicate records
    df = df.dropDuplicates()

    # Remove records with missing critical values
    df = df.dropna(
        subset=["usage_date", "resource_id", "service", "cost"]
    )

    # Remove invalid negative costs
    df = df.filter(df.cost >= 0)

    return df


def clean_telemetry_data(df):

    df = df.dropDuplicates()

    # Remove records without resource identification
    df = df.dropna(
        subset=["timestamp", "resource_id"]
    )

    # Remove impossible utilization values
    df = df.filter(
        (df.cpu_utilization >= 0) &
        (df.cpu_utilization <= 100) &
        (df.memory_utilization >= 0) &
        (df.memory_utilization <= 100)
    )

    return df


def clean_ai_usage_data(df):

    df = df.dropDuplicates()

    df = df.dropna(
        subset=["timestamp", "application", "model"]
    )

    # Remove invalid token and retry values
    df = df.filter(
        (df.input_tokens >= 0) &
        (df.output_tokens >= 0) &
        (df.retry_count >= 0)
    )

    return df


if __name__ == "__main__":

    cur, telemetry, ai_usage = load_datasets()

    cur = clean_cur_data(cur)
    telemetry = clean_telemetry_data(telemetry)
    ai_usage = clean_ai_usage_data(ai_usage)

    print("\nClean CUR Data:")
    cur.show()

    print("\nClean Telemetry Data:")
    telemetry.show()

    print("\nClean AI Usage Data:")
    ai_usage.show()
