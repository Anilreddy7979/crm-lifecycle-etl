
# CRM Lifecycle Design

## 1. Objective

The purpose of this lifecycle model is to classify each usable lead or customer into one lifecycle stage and assign it to exactly one responsible team.

The pipeline uses the fixed as-of date `2026-11-16` to ensure repeatable results.

## 2. Lifecycle Stages and Team Ownership

| Lifecycle Stage | Responsible Team | Entry Condition |
|---|---|---|
| Support Required | Service | Customer has an open, pending, or escalated high-severity ticket. |
| Renewal Due | Renewals | Customer has an order with a contract end date between the as-of date and the next 30 days. |
| New Customer | Customer Success (Onboarding) | Customer has an order placed within the last 30 days. |
| Existing Customer | Account Management | Customer has an order but does not meet the renewal or onboarding conditions. |
| Opportunity Lost | Win-back | Lead has an opportunity marked Closed Lost. |
| Qualified Lead | Enterprise Sales / Inside Sales | Lead is qualified or has an active sales opportunity. |
| New Lead | Inside Sales | Lead has a New status and no higher-priority condition applies. |
| Nurture Required | Marketing Nurture | Lead is not currently sales-ready and has no higher-priority condition. |
| Reactivation Required | Reactivation | Previously inactive lead has recently shown renewed activity. |

## 3. Routing Precedence

A lead may match multiple conditions. To ensure exactly one team assignment, apply these rules in order:

1. High-severity open support issue → Service.
2. Contract ending within 30 days → Renewals.
3. Order placed within the last 30 days → Customer Success (Onboarding).
4. Existing customer with an order → Account Management.
5. Closed Lost opportunity → Win-back.
6. Qualified lead or active opportunity → Sales team.
7. New lead → Inside Sales.
8. Previously inactive lead showing renewed activity → Reactivation.
9. Remaining usable leads → Marketing Nurture.

The first matching rule determines the final assignment.

## 4. Renewal Window

The renewal window is 30 days.

- Fixed as-of date: `2026-11-16`
- Renewal start: `2026-11-16`
- Renewal end: `2026-12-16`
- Both dates are inclusive.

A customer is eligible for renewal routing when an active order's contract end date falls within this period.

## 5. Assumptions

1. The pipeline uses `2026-11-16` as its fixed processing date rather than the system date.
2. The earliest valid creation date is used to select the canonical record when duplicate email addresses are found.
3. All related activities, opportunities, orders, and tickets must be mapped to the canonical lead ID after deduplication.
4. A high-severity unresolved ticket takes precedence over other routing conditions.
5. A 30-day renewal window is used because the assignment does not specify a renewal period.
6. A customer with an order is treated as an existing customer unless a higher-priority rule applies.

## 6. Questions for Stakeholders

1. Should the renewal window be 30, 60, or 90 days?
2. What company-size threshold should distinguish Enterprise Sales from Inside Sales?
3. Should a customer with multiple orders be routed using the earliest or latest contract end date?
4. Should a lead without an email address be retained when other information is available?
