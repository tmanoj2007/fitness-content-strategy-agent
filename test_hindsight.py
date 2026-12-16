import os

from dotenv import load_dotenv
from hindsight_client import Hindsight

load_dotenv()


def main():
    api_key = os.getenv("HINDSIGHT_API_KEY")
    if not api_key:
        print("ERROR: HINDSIGHT_API_KEY is missing. Add it to your .env file (see .env.example).")
        return

    client = Hindsight(
        base_url="https://api.hindsight.ai",
        api_key=api_key,
    )

    bank_id = "social-media-agent"

    try:
        print("Saving a test memory to Hindsight...")
        retain_response = client.retain(
            bank_id=bank_id,
            content=(
                "Creator profile: Fitness creator for beginners. Brand voice: friendly and motivating. "
                "Topic covered: 5-minute morning stretch routine. Feedback: audience liked short reels."
            ),
            context="test_memory",
            tags=["profile", "topics_covered", "feedback"],
            metadata={"type": "test_memory"},
        )
        print(f"SUCCESS: Memory saved. items_count={getattr(retain_response, 'items_count', 'unknown')}")

        print("\nRecalling memories...")
        recall_response = client.recall(
            bank_id=bank_id,
            query="What do we remember about this fitness creator and what worked?",
            budget="low",
            max_tokens=2048,
        )
        results = getattr(recall_response, "results", []) or []
        if not results:
            print("No memories returned yet.")
        else:
            for i, item in enumerate(results[:5], start=1):
                text = getattr(item, "text", "")
                print(f"{i}. {text}")

        print("\nReflecting from memory...")
        reflect_response = client.reflect(
            bank_id=bank_id,
            query="Summarize the creator profile, topics covered, and feedback in 3 bullets.",
            budget="low",
        )
        print(getattr(reflect_response, "text", str(reflect_response)))

    except Exception as e:
        print(f"ERROR: Hindsight test failed: {e}")
    finally:
        client.close()


if __name__ == "__main__":
    main()
