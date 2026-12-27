
| `ce get-cost-comparison-drivers` | |
| `budgets create-budget` (in budget JSON) | |

## Troubleshooting

| Error | Cause | Fix |
|-------|-------|-----|
| `ValidationException` on Cost Explorer | Wrong dimension key (e.g., `CHARGE_TYPE` instead of `RECORD_TYPE`) | Use `RECORD_TYPE` for charge type filtering |
| Empty results with filter | Filter value doesn't match exactly | Call `GetDimensionValues` first to get valid values |
| `AccessDeniedException` on hourly data | Hourly granularity not enabled | Enable in Cost Explorer preferences |
| `Account not registered` on Compute Optimizer | Not opted in | Run `update-enrollment-status --status Active` |
| Budgets API fails outside us-east-1 | Budgets requires us-east-1 | Set `--region us-east-1` |
| Cost Explorer `Total` empty with GroupBy | By design — totals excluded when grouping | Make separate call without GroupBy, or sum grouped results using a script |
| `AccessDeniedException` on `list-billing-views` | Missing permission | User needs `billing:ListBillingViews` permissions |
| `ValidationException` with `--billing-view-arn` | API doesn't support billing views, or malformed ARN | Check the API support table above; ARN format is `arn:aws:billing::ACCOUNT_ID:billingview/VIEW_ID` |
| Budget shows `UNHEALTHY` health status | Billing view access revoked or view deleted | Check `HealthStatus.StatusReason` in `describe-budget` output; ensure `billing:GetBillingViewData` is granted |

## Additional Resources

- AWS Cost Management User Guide: https://docs.aws.amazon.com/cost-management/
- AWS Pricing Calculator: https://calculator.aws/
- Compute Optimizer User Guide: https://docs.aws.amazon.com/compute-optimizer/
- Well-Architected Cost Optimization Pillar: https://docs.aws.amazon.com/wellarchitected/latest/cost-optimization-pillar/
