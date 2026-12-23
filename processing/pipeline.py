import subprocess
import sys
from pathlib import Path

from processing.input_normalization import resolve_dataset_path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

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
    """
    Resolve the active inputs without copying or overwriting raw files.
    Each downstream module uses read_data.load_datasets(), which applies
    the same latest-upload/sample-fallback selection.
    """
    print("\\n========== PREPARING INPUT DATASETS ==========")
    selected = {}

    for dataset_type in ("cur", "telemetry", "ai_usage"):
        path = resolve_dataset_path(dataset_type)
        selected[dataset_type] = path
        print(f"{dataset_type.upper()}: {path.name}")

    return selected


def run_pipeline_step(module_name):
    print(f"\\n========== RUNNING: {module_name} ==========")

    result = subprocess.run(
        [sys.executable, "-m", module_name],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )

    if result.stdout:
        print(result.stdout)

    if result.returncode != 0:
        if result.stderr:
            print(result.stderr)
        raise RuntimeError(f"Pipeline failed at step: {module_name}")

    print(f"Completed: {module_name}")


def run_pipeline():
    print("\\n========== PIPELINE STARTED ==========")
    selected_files = prepare_input_files()

    completed_steps = []
    for step in PIPELINE_STEPS:
        run_pipeline_step(step)
        completed_steps.append(step)

    print("\\n========== PIPELINE COMPLETED ==========")

    return {
        "status": "completed",
        "message": "Pipeline executed successfully.",
        "steps_completed": len(completed_steps),
        "input_files": {
            dataset_type: path.name for dataset_type, path in selected_files.items()
        },
    }


if __name__ == "__main__":
    print(run_pipeline())
