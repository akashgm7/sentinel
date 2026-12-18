# 90-second walkthrough

- 0–15 seconds. Enter the private demo as Engineer and open Overview under Sandbox. Point to live samples for ten routes and measured p95. Explain that resource counters are simulated.
- 15–30. Click Run Live Incident Demo. Observe the HTTP 504, latency increase and trace ID for Payment. The incident exists because a probe failed.
- 30–50. Start investigation. Show log, metric and runbook events and the matching trace. Explain the RULE-BASED DEMO label. Open a retrieved passage.
- 50–65. Review the low-risk action. Approve recovery and confirm. Point out both successful probes and Resolved. Rejecting keeps the fault active.
- 65–80. Generate report, download PDF and open Audit. Show the approval, execution and verification events.
- 80–90. Return to Overview. Current health is green while the historical spike remains. Mention that the fixture benchmark is a regression check.

If a previous payment fault remains active, open it from Incidents and complete or stop it first. An administrator may reset the sandbox. Stopped incidents are never counted as verified recoveries.
