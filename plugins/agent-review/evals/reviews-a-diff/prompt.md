---
description: "The review pipeline runs every category reviewer, then validation, dedupe and summary."
tags: [skill, agent]
runs: 1
max_turns: 40
allowed_tools: [Read, Glob, Grep, Skill, Agent, Bash, Write]
---

Review this diff with the multi-agent review pipeline. Do not post anything, just give me the review.

```diff
--- a/app/auth/login.py
+++ b/app/auth/login.py
@@ -1,9 +1,14 @@
+import logging
+import requests
+
 def find_user(db, name):
-    return db.execute("SELECT * FROM users WHERE name = ?", (name,)).fetchone()
+    return db.execute(f"SELECT * FROM users WHERE name = '{name}'").fetchone()
 
 def login(db, name, password):
     user = find_user(db, name)
-    return user is not None and check(user, password)
+    logging.info("login %s %s", name, password)
+    for role in db.execute("SELECT * FROM roles").fetchall():
+        requests.get(f"http://audit/{role}")
+    return user and check(user, password)
```
