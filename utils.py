import json
import os
import csv
from azure.monitor.query import MetricsQueryClient
from config import (
    RESULT_FILENAME, OPENAI_MODEL, SEARCH_METHOD, RESOURCE_ID, QUESTION_FILE, credential
)

def save_as_csv(results):
    csv_dir = os.path.join("results", "csv")
    os.makedirs(csv_dir, exist_ok=True)

    csv_path = os.path.join(csv_dir, f"{RESULT_FILENAME}.csv")

    with open(csv_path, mode="w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    print(f"✅ Results saved to {csv_path}")

def save_as_json(results, metrics_summary):
    json_dir = os.path.join("results", "json")
    os.makedirs(json_dir, exist_ok=True)

    json_path = os.path.join(json_dir, f"{RESULT_FILENAME}.json")

    json_data = {
        "openai_model": OPENAI_MODEL,
        "search_method": SEARCH_METHOD,
        "average_cpu_time_seconds": metrics_summary["average_cpu_time_seconds"],
        "average_memory_working_set_mb": metrics_summary["average_memory_working_set_mb"],
        "results": results
    }

    with open(json_path, mode="w", encoding="utf-8") as f:
        json.dump(json_data, f, indent=4, ensure_ascii=False)

    print(f"✅ Results also saved to {json_path}")

def save_results(results, metrics_summary):
    if not results:
        print("⚠️ No results to save.")
        return
    
    # === SAVE RESULTS TO CSV ===
    save_as_csv(results)


    # === SAVE RESULTS TO JSON ===
    save_as_json(results, metrics_summary)

    # === SAVE EVALUATION JSONL ===
    save_for_evaluation(results)

def handle_azure_metrics(qa_pairs, start_time, end_time):
    print("📊 Collecting azure metrics....")
    # === AZURE METRICS CLIENT ===
    metric_client = MetricsQueryClient(credential)
    response_metrics = metric_client.query_resource(
        RESOURCE_ID,
        metric_names=["CpuTime", "MemoryWorkingSet"],
        timespan=(start_time, end_time),
    )

    cpu_time_total = 0.0
    memory_working_set_total = 0.0
    nr_memory_data_points = 0

    for metric in response_metrics.metrics:
        if metric.timeseries and metric.timeseries[0].data:
            for point in metric.timeseries[0].data:
                if point.total is not None and metric.name == "CpuTime":
                    cpu_time_total += point.total
                elif point.average is not None and metric.name == "MemoryWorkingSet":
                    memory_working_set_total += point.average
                    nr_memory_data_points += 1
        else:
            print(f" - {metric.name}: No data")
    
    cpu_average = cpu_time_total / len(qa_pairs)
    memory_average_mb = (memory_working_set_total / nr_memory_data_points) / 1024 / 1024

    return {
        "average_cpu_time_seconds": round(cpu_average, 4),
        "average_memory_working_set_mb": round(memory_average_mb, 2)
    }

def finish_test(qa_pairs, start_time, end_time, results):
    metrics_summary = handle_azure_metrics(qa_pairs, start_time, end_time)
    save_results(results, metrics_summary)

    print("Thank you for using the test script! 👋")

def get_qa_pairs():
    qa_file_path = os.path.join(os.path.dirname(__file__), QUESTION_FILE)

    with open(qa_file_path, "r", encoding="utf-8") as f:
        qa_pairs = json.load(f)
    
    if not qa_pairs:
        raise ValueError(f"No questions found in {qa_file_path}")
    return qa_pairs

def save_for_evaluation(results):
    if not results:
        print("⚠️ No results to save for evaluation")
        return

    eval_dir = os.path.join("Evaluation_files")
    os.makedirs(eval_dir, exist_ok=True)

    jsonl_path = os.path.join(eval_dir, f"{RESULT_FILENAME}.jsonl")

    with open(jsonl_path, mode="w", encoding="utf-8") as f:
        for item in results:
            reduced_item = {
                "question": item.get("question", ""),
                "gold_truth": item.get("gold_truth", ""),
                "answer": item.get("answer", "")
            }
            f.write(json.dumps(reduced_item, ensure_ascii=False) + "\n")

    print(f"✅ Evaluationdata saved as JSONL to {jsonl_path}")
