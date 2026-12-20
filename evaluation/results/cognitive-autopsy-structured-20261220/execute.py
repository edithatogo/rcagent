"""Execute both already-frozen plans once; resource failures stay observed."""

import argparse
from pathlib import Path

from hosted import STUDY, task_path
from study import ARMS, HERE, digest, read, reviewed_sources, write

from tools.document_run import run_document_batch
from tools.evidence_core import fingerprint


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", type=Path, required=True)
    args = parser.parse_args()
    reviewed_sources()
    task = task_path()
    authorization = read(HERE / "execute-authorization.json")
    review_path = HERE / "setup/frozen-plan-review.json"
    review = read(review_path)
    if (
        authorization.get("study_id") != STUDY
        or authorization.get("phase") != "execute"
        or authorization.get("model_calls_authorized") is not True
        or authorization.get("review_sha256") != digest(review_path)
        or review.get("status") != "approved_for_execution"
        or review.get("model_calls") != 0
    ):
        raise ValueError("the exact hosted plans have not been admitted for execution")
    matched = read(args.freeze / "matched-plans.json")
    admitted = []
    for arm in ARMS:
        frozen = args.freeze / arm
        plan, protocol = read(frozen / "run-plan.json"), read(frozen / "protocol.json")
        pin = (frozen / "run-plan.fingerprint").read_text().strip()
        if (
            pin != matched["plans"][arm]["fingerprint"]
            or fingerprint(plan) != pin
            or protocol["decoding_arm"] != arm
        ):
            raise ValueError("matched frozen plan identity changed")
        if (
            authorization["plan_fingerprints"][arm] != pin
            or review["plan_fingerprints"][arm] != pin
        ):
            raise ValueError("authorization or review identifies another plan")
        work = Path(protocol["work_path"])
        if work != task / "work" / arm or work.exists():
            raise ValueError("execution requires the exact fresh hosted work identity")
        admitted.append((plan, pin, work))
    # Validate both identities before the first invocation. document_run still
    # verifies every consumed artifact before every individual worker.
    for plan, pin, work in admitted:
        work.mkdir(parents=True, mode=0o700)
        for name in ("runs", "outputs", "tmp", "hf-empty", "torch-empty"):
            (work / name).mkdir(mode=0o700)
        inspection = run_document_batch(
            plan, expected_plan_fingerprint=pin, output_root=work / "runs"
        )
        write(work / "execution.json", inspection)
        print(inspection)


if __name__ == "__main__":
    main()
