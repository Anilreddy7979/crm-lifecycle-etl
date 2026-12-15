# CRM Lifecycle Design

## 1. Objective

The purpose of this lifecycle model is to classify each usable lead or customer into exactly one lifecycle stage and assign it to one responsible team.

The pipeline uses the fixed as-of date `2026-11-16` to ensure repeatable and consistent results.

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
| Reactivation Required | Reactivation | Previously lost lead has recent activity and no Closed Lost opportunity record. |
| Nurture Required | Marketing Nurture | Remaining usable leads that do not meet higher-priority routing conditions. |

## 3. Routing Precedence

A lead may match multiple conditions. To ensure exactly one team assignment, apply these rules in order:

1. High-severity unresolved support ticket (open, pending, or escalated) → Service.
2. Contract ending within 30 days → Renewals.
3. Order placed within the last 30 days → Customer Success (Onboarding).
4. Existing customer with an order → Account Management.
5. Closed Lost opportunity → Win-back.
6. Qualified lead or active opportunity → Sales team.
7. New lead → Inside Sales.
8. Previously lost lead with recent activity and no Closed Lost opportunity → Reactivation.
9. Remaining usable leads → Marketing Nurture.

The first matching rule determines the final assignment.

## 4. Lead Scoring and Priority

Lead engagement scores are calculated using activities from the 30-day period ending on the fixed as-of date.

### Activity Weights

| Activity | Weight |
|---|---:|
| Demo Request | 20 |
| Meeting | 15 |
| Call | 10 |
| Form Submit | 8 |
| Web Visit | 3 |
| Email Open | 1 |

The total engagement score is calculated by adding the weights of eligible recent activities for each lead.

### Priority Assignment

| Engagement Score | Priority |
|---|---|
| 40 or above | High |
| 20–39 | Medium |
| Below 20 | Low |

## 5. Renewal Window

The renewal window is 30 days.

- Fixed as-of date: `2026-11-16`
- Renewal start: `2026-11-16`
- Renewal end: `2026-12-16`
- Both dates are inclusive.

A customer is eligible for renewal routing when an order's contract end date falls within this period.

## 6. Assumptions and Business Decisions

1. The pipeline uses `2026-11-16` as its fixed processing date rather than the system date.
2. The earliest valid creation date is used to select the canonical record when duplicate email addresses are found.
3. If creation dates are equal, the lexicographically smallest lead ID is selected as the canonical record.
4. All related activities, opportunities, orders, and tickets are mapped to the canonical lead ID after deduplication.
5. A high-severity unresolved ticket takes precedence over other routing conditions.
6. A 30-day renewal window is used because the assignment does not specify a renewal period.
7. A customer with an order is treated as an existing customer unless a higher-priority rule applies.
8. Companies with 250 or more employees are assigned to Enterprise Sales when sales routing applies.
9. Companies with fewer than 250 employees are assigned to Inside Sales when sales routing applies.
10. Missing company-size values default to Inside Sales when sales routing applies.
11. Missing optional lead fields, including email and phone, do not automatically result in rejection.
12. Exact duplicate activity records are removed during transformation.
13. Multiple orders and support tickets for the same lead are valid business records and are retained.
14. Lost and disqualified lead statuses are treated as separate business states.
15. Invalid foreign-key records are quarantined with a rejection reason rather than loaded into the warehouse.

## 7. Questions for Stakeholders

1. Should the renewal window be 30, 60, or 90 days?
2. Is 250 employees the appropriate threshold for Enterprise Sales?
3. Should a customer with multiple orders be routed using the earliest or latest contract end date?
4. Should a lead without an email address be retained when other contact information is available?
5. Should the lead scoring weights and priority thresholds be adjusted based on actual sales conversion data?