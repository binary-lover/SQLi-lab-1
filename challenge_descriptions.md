
# Complex Suite - Challenges Overview

- union: Union-based extraction via /challenge/union (search). Hidden flags in `secrets` table.
- login: Classic auth bypass in /challenge/login (username/password concatenated).
- error: Trigger SQL errors in /challenge/error to leak info.
- blind: Boolean blind through /challenge/blind (FOUND/NOT FOUND responses).
- time: Simulated time-based in /challenge/time (use /*SLEEP:n*/ token).
- second: Second-order: submit feedback, admin may execute stored content at /admin/view_feedback?run=1
- api: /api/users - large dataset API (pagination), useful for enumeration and automation.
