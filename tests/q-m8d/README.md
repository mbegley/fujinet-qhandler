# M8d size probes

Run `bash tests/q-m8d/run.sh /new/private/output` from fujinet-qhandler with the cc65 and
py65 baseline environment. Only use these images under the probes. They are
incomplete wire experiments and must never be installed on a running service.
In particular the isolated selector size delta deliberately leaves the old
wire number in place. Only the combined build measures both changes.

The profile probe supplies synthetic H/T/U and intercepts editor writes at
CIOV. The selector probe stops at publication routing and stubs successful
requests. It checks body bytes and locally rejected paths. Its traffic
estimates assume one terminal U per T. Neither probe simulates SQL or the
worker's ownership transition.

For the historical live checks below, set `FUJI` to a checkout of
`04e6b3975394b26f325c91190b466efb82a1be9a` with its wire 2 ROM driver.
For the separate live wire 2.0 check, run `python3 "$FUJI/tests/q-baseline/start_loss.py"`
from a fresh directory beside the pinned enabled dist directory. The test
launches an isolated service on a temporary fixture. No OS or ROM required.
See [analysis](../../docs/q-m8d.md).

For live selector measurements use two fresh directories beside that dist.
Place the staged M8a and M8c images in their respective directories as
QHANDLER.XEX. Run the following once in each and compare from Fuji.

```sh
python3 "$FUJI/tests/q-m8d/historical.py" "$ASSETS/ATARIBAS.ROM" "$ASSETS/ATARIXL.ROM"
python3 "$FUJI/tests/q-baseline/windows.py" --compare "$REFERENCE" "$CURRENT"
```
