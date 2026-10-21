# Template demo

This page exists only while a repo still carries the bc-template demo. It sends one synthetic output through the shared tools so that `make verify` exercises every one of them. Delete it in M1, together with the other demo files listed in docs/MAINTAINING.md.

<!-- caveat:template-demo-synthetic -->The demo output is synthetic. Its file and field names start with `SYNTHETIC_`, and it holds no game data.

The demo output holds <!-- claim:template-demo-record-count -->3<!-- /claim --> records. `make claims` rewrites that number from the file, and `make verify` fails if they disagree.

The command below is run by `make examples`. It checks that the demo output is in canonical JSON form and changes nothing.

```console example
$ python tools/stable_json.py --check template_demo/output/SYNTHETIC_demo_output.json
ok: 1 file(s) already canonical
```
