
# Overview of Challenges and Routes

Routes:
- /login : POST form. Vulnerable to SQLi for authentication bypass.
- /search?q=... : GET search. Vulnerable to UNION-based extraction.
- /user?id=... : GET. Error messages leak SQL output / structure.
- /blind?q=... : GET. Blind boolean (response length indicates true/false)
- /time?q=... : GET. Time-based injection using MySQL SLEEP()
- /stored : POST form calling a stored procedure `search_proc(param)` which concatenates user input in dynamic SQL.
- /comment : store arbitrary comment (second-order vulnerability) used later by /dangerous_view/<id>

Flags are placed in `secrets` table. Additional easter-flag placed as comment id 1337 content.
