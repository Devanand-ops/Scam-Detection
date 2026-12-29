
import json

from src.text_detection.context_analyzer import (
    analyze_context
)


def main():

    print("===== CONTEXTUAL SCAM ANALYZER =====")

    while True:

        content = input(
            "\nEnter message (or exit): "
        )

        if content.strip().lower() == "exit":

            break

        result = analyze_context(content)

        print(
            json.dumps(
                result,
                indent=4,
                ensure_ascii=False
            )
        )


if __name__ == "__main__":

    main()
