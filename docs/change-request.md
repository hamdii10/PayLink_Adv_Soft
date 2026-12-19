# ElectroCo change request
Baseline uses v1 REST JSON: meter_number, reference, amount as EGP string. V2 changed to meter_id, payment_id, amount_piasters and payment_state/detail. All v2 operations (inquiry, pay and status) use HMAC-SHA256 over the exact request body, sent in X-Signature. The mock exposes both contracts so baseline and final adapter can be independently tested.

Change commit: 242b0e1. `git show --name-only --format=oneline 242b0e1` lists exactly app/integrations/electroco.py. No edits to payment orchestration, wallet, fees, fraud or state module in that change. 20 tests passed before and after; unsigned v2 request rejection added as explicit test.
