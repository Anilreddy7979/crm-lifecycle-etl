
# Project Decisions and Assumptions

## 1. Fixed Processing Date

Use `2026-11-16` as the fixed as-of date for all lifecycle calculations.

## 2. Renewal Window

Use a 30-day renewal window.

Contract end dates from `2026-11-16` through `2026-12-16` are eligible.

## 3. Duplicate Lead Handling

- Normalize email addresses to lowercase and remove surrounding spaces.
- Identify duplicate leads using normalized email.
- Retain the record with the earliest valid creation date.
- If creation dates are equal, retain the lexicographically smallest lead ID.
- Remap related records to the canonical lead ID.

## 4. Company-Size Routing

Use 250 employees as the assumed Enterprise Sales threshold.

- 250 or more employees: Enterprise Sales.
- Below 250 employees: Inside Sales.
- Missing company size: Inside Sales.

This threshold is an assumption because no official company-size policy was provided.

## 5. Lead Status Normalization

Normalize status capitalization and whitespace while preserving the original meaning.

Supported statuses:

- New
- Qualified
- Working
- Converted
- Disqualified
- Lost

Do not combine Lost and Disqualified.

## 6. Missing Values

Missing optional fields should not automatically cause a record to be rejected.

Missing email addresses require separate usability validation.

## 7. Activity Deduplication

Remove exact duplicate activity records to avoid counting the same activity more than once.
