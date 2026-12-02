#!/bin/bash
# Fail if banned terms appear in the given directory (default: docs).
set -euo pipefail
root="${1:-docs}"
pattern='\b(?:in-person|in person|on-site|onsite|corporate|team training|workshop for|tuition|cohort|zollege|mindpress school|austin ai academy|office hours|hire a grad|waitlist)\b'
hits=$(rg -i -n -e "$pattern" "$root" || true)
if [ -n "$hits" ]; then
  echo "$hits"
  echo "banned-term scan: FAIL" >&2
  exit 1
fi
echo "banned-term scan: OK ($root)"
