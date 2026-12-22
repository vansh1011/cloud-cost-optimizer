
import shutil
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"


DATASET_FILES = {
    "cur": "cur_data.csv",
    "telemetry": "telemetry.csv",
    "ai_usage": "ai_usage.csv",
}


PIPELINE_STEPS = [
    "processing.integrate_data",
    "processing.ai_cost_analysis",
    "processing.build_gold",
    "analytics.infrastructure_analyzer",
    "analytics.savings_estimator",
    "analytics.confidence_evaluator",
    "recommendations.recommendation_engine",
    "recommendations.ranking_engine",
    "backend.load_recommendations",
]


def prepare_input_files():
    """Copy the latest uploaded datasets to the expected filenames."""

    for dataset_type, expected_filename in DATASET_FILES.items():
        dataset_dir = RAW_DIR / dataset_type

        if not dataset_dir.exists():
            raise FileNotFoundError(
                f"Dataset directory not found: {dataset_dir}"
            )

        uploaded_files = [
            file for file in dataset_dir.glob("*.csv")
            if file.name != expected_filename
        ]

        if uploaded_files:
            latest_file = max(
                uploaded_files,
                key=lambda file: file.stat().st_mtime,
            )
        else:
            latest_file = dataset_dir / expected_filename

        if not latest_file.exists():
            raise FileNotFoundError(
                f"No CSV file found for dataset: {dataset_type}"
            )

        destination = dataset_dir / expected_filename

        if latest_file != destination:
            shutil.copy2(latest_file, destination)

        print(
            f"Prepared {dataset_type}: {latest_file.name}"
        )


def run_pipeline_step(module_name):
    """Execute one pipeline module."""

    print(f"\nRunning: {module_name}")

    result = subprocess.run(
        [sys.executable, "-m", module_name],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )

    if result.stdout:
        print(result.stdout)

    if result.returncode != 0:
        print(result.stderr)

        raise RuntimeError(
            f"Pipeline failed at step: {module_name}"
        )

    print(f"Completed: {module_name}")


def run_pipeline():
    """Execute the complete cloud cost optimization pipeline."""

    print("\n========== PIPELINE STARTED ==========")

    prepare_input_files()

    for step in PIPELINE_STEPS:
        run_pipeline_step(step)

    print("\n========== PIPELINE COMPLETED ==========")

    return {
        "status": "completed",
        "message": "Pipeline executed successfully.",
        "steps_completed": len(PIPELINE_STEPS),
    }


if __name__ == "__main__":
    result = run_pipeline()
    print(result)
