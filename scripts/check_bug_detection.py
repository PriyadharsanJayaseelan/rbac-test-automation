"""
Proves the suite catches real bugs.

CI runs the tests against the bug-injected build (pytest --inject-bugs), which
SHOULD fail. This script reads that run's JUnit XML and checks that every
seeded bug made at least one of its guard tests fail.

Usage: python scripts/check_bug_detection.py reports/junit-buggy.xml
"""

import sys
import xml.etree.ElementTree as ET

# bug -> list of (test function name, text that must appear in the test id)
GUARD_TESTS = {
    "BUG-1  Metadata-only PATCH skips permission checks (privilege escalation)": [
        ("test_analyst_cannot_restrict_own_report", ""),
        ("test_restricted_report_stays_hidden_after_metadata_only_update", ""),
        ("test_rbac_matrix", "unrestrict_report"),
    ],
    "BUG-2  Whitespace-only report title is accepted": [
        ("test_invalid_payload_is_rejected_with_400", "whitespace-title"),
        ("test_blank_title_shows_validation_error", "whitespace"),
    ],
    "BUG-3  'New report' button is shown to viewers": [
        ("test_new_report_button_visibility", "viewer"),
    ],
}


def failed_tests(junit_path):
    root = ET.parse(junit_path).getroot()
    failed = []
    for case in root.iter("testcase"):
        if case.find("failure") is not None or case.find("error") is not None:
            failed.append(case.get("name", ""))
    return failed


def is_guard(test_name, func, id_part):
    return test_name.split("[")[0] == func and id_part in test_name


def main(junit_path):
    failed = failed_tests(junit_path)
    all_caught = True
    matched = set()

    print(f"Tests that failed against the bug-injected build: {len(failed)}\n")
    for bug, guards in GUARD_TESTS.items():
        catchers = [t for t in failed if any(is_guard(t, f, i) for f, i in guards)]
        matched.update(catchers)
        status = "CAUGHT " if catchers else "MISSED "
        all_caught &= bool(catchers)
        print(f"[{status}] {bug}")
        for name in catchers:
            print(f"            by {name}")

    unexpected = [t for t in failed if t not in matched]
    if unexpected:
        print("\nOther failures (not mapped to a seeded bug, worth a look):")
        for name in unexpected:
            print(f"  - {name}")

    caught = sum(
        1 for guards in GUARD_TESTS.values()
        if any(is_guard(t, f, i) for t in failed for f, i in guards)
    )
    print(f"\nResult: {caught}/{len(GUARD_TESTS)} seeded bugs caught.")
    return 0 if all_caught else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
