# Store policies (drafts, 20 Nov 2026)

Paste into Shopify admin > Settings > Policies (the app tokens lack `write_legal_policies`):
- shipping_policy.html -> Shipping policy
- refund_policy.html -> Refund policy (return/withdrawal periods: EU 14 days, Colombia 5 business days,
  Chile 10 days, Mexico 5 business days; opened cosmetics excluded for hygiene). Confirm against Hypercape's
  actual return process (return address, who pays) and have a lawyer review.
- terms.html -> Terms of service
The privacy policy is Shopify's generated one (already published). A Contact information policy
(legal name, address, phone, registration number) is required for EU customers and still needs the owner's details.

Live page built from the shipping policy: /pages/shipping ("Shipping & delivery"), linked in the footer.
