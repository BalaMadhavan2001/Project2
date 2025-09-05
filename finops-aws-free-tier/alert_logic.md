# Alert/Flag Logic

We flag services as:
- **AT_RISK** when:
  - `pct_forecast >= 95` (forecasted monthly usage >= 95% of free-tier limit), OR
  - `pct_mtd >= 85` (month-to-date usage >= 85% of limit).

- **BREACHED** when:
  - `pct_forecast >= 105`, OR
  - `pct_mtd >= 100`.

Additionally, if any `costs_daily.unblended_cost > 0`, it means billing has started for that service.

You can mirror this logic in Grafana alert rules:
- Expression A: latest `pct_forecast` by service
- Expression B: latest `pct_mtd` by service
- Condition: `A >= 95 OR B >= 85` (AT_RISK) and `A >= 105 OR B >= 100` (BREACHED)

For email/Slack, either use Grafana Alerting's contact points or extend the Python puller to push to SNS/SES.
