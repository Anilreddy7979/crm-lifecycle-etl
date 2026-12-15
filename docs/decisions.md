# Project Decisions and Assumptions

## 1. Fixed Processing Date

Use `2026-11-16` as the fixed as-of date for all lifecycle calculations.

- The processing date must be supplied explicitly through the command-line argument `--as-of-date`.
- Do not use the system's current date.
- This ensures repeatable and consistent ETL results.

## 2. Renewal Window

Use a 30-day renewal window.

- Renewal start: `2026-11-16`
- Renewal end: `2026-12-16`
- Both dates are inclusive.

An order is eligible for renewal routing when its contract end date falls within this period.

## 3. Duplicate Lead Handling

- Normalize email addresses to lowercase and remove surrounding spaces.
- Identify duplicate leads using normalized email addresses.
- Retain the record with the earliest valid creation date.
- If creation dates are equal, retain the lexicographically smallest lead ID.
- Preserve leads with missing email addresses instead of automatically rejecting them.
- Remap related activities, opportunities, orders, and tickets to the canonical lead ID.

## 4. Company-Size Routing

Use 250 employees as the assumed Enterprise Sales threshold.

- 250 or more employees: Enterprise Sales.
- Below 250 employees: Inside Sales.
- Missing company size: Inside Sales when sales routing applies.

This threshold is an assumption because no official company-size policy was provided.

## 5. Lead Status Normalization

Normalize status capitalization and surrounding whitespace while preserving the original meaning.

Supported statuses:

- New
- Qualified
- Working
- Converted
- Disqualified
- Lost

Do not combine Lost and Disqualified because they represent different business states.

## 6. Missing Values and Data Cleaning

- Missing optional fields should not automatically cause a record to be rejected.
- Missing email addresses are retained when other available information allows the lead to remain usable.
- Normalize country names into consistent values.
- Remove non-numeric characters from phone numbers and treat numbers shorter than 10 digits as invalid.
- Convert date columns into consistent datetime values.
- Convert opportunity and order amounts into numeric values.
- Invalid foreign-key records are quarantined with a rejection reason.

Phone validation is basic format validation and does not guarantee that a number is active or valid internationally.

## 7. Activity Deduplication and Lead Scoring

- Remove exact duplicate activity records to avoid counting the same activity more than once.
- Retain multiple orders and support tickets belonging to the same lead because they represent valid business relationships.
- Calculate engagement scores using activities from the 30-day period ending on the fixed as-of date.

### Activity Weights

| Activity | Weight |
|---|---:|
| Demo Request | 20 |
| Meeting | 15 |
| Call | 10 |
| Form Submit | 8 |
| Web Visit | 3 |
| Email Open | 1 |

### Priority Thresholds

| Engagement Score | Priority |
|---|---|
| 40 or above | High |
| 20–39 | Medium |
| Below 20 | Low |

These weights and thresholds are initial business assumptions and can be adjusted using actual conversion data.

## 8. Lifecycle Routing Precedence

A lead must be assigned to exactly one lifecycle stage and one responsible team.

Apply routing rules in the following order:

1. High-severity unresolved ticket (open, pending, or escalated) → Service.
2. Contract ending within the renewal window → Renewals.
3. Order placed within the last 30 days → Customer Success.
4. Existing customer with an order → Account Management.
5. Closed Lost opportunity → Win-back.
6. Qualified lead or active opportunity → Enterprise Sales or Inside Sales.
7. New lead → Inside Sales.
8. Previously lost lead with recent activity and no Closed Lost opportunity → Reactivation.
9. Remaining usable leads → Marketing Nurture.

The first matching condition determines the final assignment.

## 9. Warehouse Loading and Idempotency

- Use SQLite as the relational warehouse.
- Store the processing date and rule version for every ETL run.
- Generate a unique run identifier using the processing date and rule version.
- Re-running the same date with the same rule version replaces that run's records instead of creating duplicates.
- Running the same date with a different rule version preserves the previous version's records.

This supports repeatable processing and historical rule-version comparisons.

## 10. Output and Rejection Handling

- Export separate CSV queues for each responsible team.
- Export invalid foreign-key records into separate rejection CSV files.
- Include rejection reasons for quarantined records.
- Export duplicate lead ID mappings for auditability.
- Retain output files so that routing decisions and rejected records can be reviewed.

## 11. Future Improvements

The following decisions may require stakeholder confirmation:

1. Whether the renewal window should be 30, 60, or 90 days.
2. Whether 250 employees is the appropriate Enterprise Sales threshold.
3. Whether lead scoring weights should be adjusted using actual sales conversion data.
4. Whether additional phone-number validation should be introduced.
5. Whether lifecycle rules should support configurable thresholds instead of fixed values.