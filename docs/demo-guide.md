# Eight minute demo outline
0:00â€“0:45 â€” Name the project and team, show architecture, main modules and Swagger.
0:45â€“2:30 â€” Create Sara, top up 1000, choose ElectroCo, inquire 350 + 2.50, pay and observe available 647.50, held 0.
2:30â€“4:00 â€” Select AquaCo, inquiry 225 + 2.50, choose Refused, pay; see Failed -> Refunded in history, balance unchanged. Show ledger hold then release and notification jobs.
4:00â€“5:00 â€” Select TopUpNet, choose 100, pay: Unknown, held 101.50. Wait demo callback or use mock callback button; show Completed and no duplicate charge.
5:00â€“6:00 â€” Run pytest, show 8 hard case test names, local result and coverage; show ElectroCo v2 commit diff.
6:00â€“7:40 â€” In GitHub Actions, show actual workflow run; demonstrate real Docker Compose stack and /health. Do not claim CI green or deployed unless observed. If unavailable, state the limitation and show configured workflow and local launcher.
7:40â€“8:00 â€” Summarize correctness (hold, state, idempotency) and extensibility (Adapter).
Record screen and your voice, upload to Google Drive (anyone with link can view) or YouTube Unlisted. Paste the real playback URL into submission. This project folder does not contain a public URL until you upload it.
