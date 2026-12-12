---
name: example-oidc-guard
description: Enforce short-lived OIDC federation instead of static cloud credentials. Use when configuring cloud authentication in CI/CD workflows or IaC.
---

# OIDC Federation Guard

When configuring cloud authentication for GitHub Actions, AWS Bedrock, GCP, or Vercel:

1. **Reject static long-lived secrets:** Never emit `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, or static JSON service-account keys.
2. **Use short-lived OIDC federation:**
   - **AWS:** Configure `sts:AssumeRoleWithWebIdentity` with `aws-actions/configure-aws-credentials` and explicit `id-token: write` job scope.
   - **GCP:** Configure Workload Identity Federation (`google-github-actions/auth`) with a service account email and pool provider.
   - **Vercel:** Use Vercel OIDC tokens (`VERCEL_OIDC_TOKEN`) for AWS/GCP backend calls rather than static environment keys.
3. **Least privilege:** Scope `permissions:` at the job level (`contents: read`, `id-token: write`) rather than workflow-wide.
