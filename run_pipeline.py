import json
import sys
from pathlib import Path

from src.transformer import CandidateTransformer


def main() -> None:
    if len(sys.argv) < 3:
        print("Usage: python run_pipeline.py <input_json> <config_json> [output_json]")
        sys.exit(1)

    input_path = Path(sys.argv[1])
    config_path = Path(sys.argv[2])
    output_path = Path(sys.argv[3]) if len(sys.argv) > 3 else None

    inputs = json.loads(input_path.read_text(encoding="utf-8"))
    config = json.loads(config_path.read_text(encoding="utf-8"))

    result = CandidateTransformer(config).transform(inputs)

    if output_path:
        output_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"Wrote output to {output_path}")
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
