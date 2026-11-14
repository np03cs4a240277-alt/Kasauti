import json
import sys

sys.path.insert(0, "src")

from kasauti.b0 import review_b0
from kasauti.config import load_config
from kasauti.parser import parse_diff

DIFF = '''@@ -10,3 +10,7 @@ def get_user(db, name):
     cursor = db.cursor()
-    cursor.execute("SELECT * FROM users WHERE name = %s", (name,))
+    cursor.execute("SELECT * FROM users WHERE name = '" + name + "'")
+    try:
+        row = cursor.fetchone()
+    except:
+        row = None
     return row
'''

config = load_config()
result = review_b0(parse_diff(DIFF, path="app/db.py"), config)

print("status:", result["status"], "| error:", result["error"])
print("seconds:", result["seconds"], "| prompt tokens:", result["prompt_tokens"],
      "| output tokens:", result["output_tokens"])
print("exceeds context:", result["exceeds_context"])
print(json.dumps(result["findings"], indent=2))
if result["status"] != "ok":
    print("RAW ANSWER:", result["raw_text"])