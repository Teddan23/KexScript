import requests
import time
import json
from datetime import datetime, timezone, timedelta
from utils import finish_test, get_qa_pairs
from config import (
    ENDPOINT, get_headers
)

qa_pairs = get_qa_pairs()

start_time = datetime.now(timezone.utc)

results = []

# === LOOP THROUGH Q&A PAIRS ===
for qa in qa_pairs:
    QUESTION = qa["question"]
    GOLD_TRUTH = str(qa["gold_truth"])

    print(f"Fråga: {QUESTION}")

    payload = {
        "messages": [
            {"role": "user", "content": QUESTION},
        ],
        "conversation_id": "test-001"
    }

    start = time.time()

    try:
        response = requests.post(
            ENDPOINT,
            headers=get_headers(),
            json=payload,
            timeout=300,
        )
        response.raise_for_status()
    except requests.exceptions.Timeout:
        end_time = max(datetime.now(timezone.utc), start_time + timedelta(minutes=1))
        finish_test(qa_pairs, start_time, end_time, results)
        raise RuntimeError(f"Timeout efter 300 sekunder (5 minuter) på fråga: {QUESTION}")
    except requests.exceptions.HTTPError as e:
        end_time = max(datetime.now(timezone.utc), start_time + timedelta(minutes=1))
        finish_test(qa_pairs, start_time, end_time, results)

        try:
            error_text = response.text
        except Exception:
            error_text = "<Could not extract error text>"

        raise RuntimeError(
            f"HTTP-error at question: {QUESTION}\n"
            f"Status code: {response.status_code}\n"
            f"Error message: {str(e)}\n"
            f"Server response (response.text):\n{error_text}"
        ) from e
    except requests.exceptions.RequestException as e:
        end_time = max(datetime.now(timezone.utc), start_time + timedelta(minutes=1))
        finish_test(qa_pairs, start_time, end_time, results)
        raise RuntimeError(f"HTTP-error at question: {QUESTION}\nDetails: {e}")
    
    
    end = time.time()

    elapsed_time_ms = round((end - start) * 1000, 2)

    data = json.loads(response.text)

    messages = data.get("choices", [{}])[0].get("messages", [])
    
    ANSWER = next(
        (msg['content'] for msg in messages if msg['role'] == 'assistant'),
        None
    )

    if not ANSWER:
        end_time = max(datetime.now(timezone.utc), start_time + timedelta(minutes=1))
        finish_test(qa_pairs, start_time, end_time, results)
        raise RuntimeError(f"No answer was generated for question: {QUESTION}")


    usage = data.get("usage")
    if usage:
        prompt_tokens = usage.get("prompt_tokens", 0)
        completion_tokens = usage.get("completion_tokens", 0)
        total_tokens = usage.get("total_tokens", 0)
    else:
        print("⚠️ Ingen token-usage-data i svaret")
    
    results.append({
        "question": QUESTION,
        "gold_truth": GOLD_TRUTH,
        "answer": ANSWER,
        "response_time_ms": elapsed_time_ms,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
    })

    time.sleep(20)

end_time = max(datetime.now(timezone.utc), start_time + timedelta(minutes=1))

finish_test(qa_pairs, start_time, end_time, results)


