# MetroGoose - Architecture

## Flow

```mermaid
flowchart LR
  pdf["PDF upload<br/>statements, receipts"] --> imp["Importer<br/>detect, parse, check"]
  imp --> tag["Tagging<br/>rules, then AI for unknowns"]
  tag --> db[("PostgreSQL")]
  imp --> match["Receipt matching<br/>receipt to bank payment"]
  match --> db
  db --> ledger["Ledger service<br/>every figure"]
  ledger --> api["FastAPI /api"]
  api --> web["Vue app"]
```

A file is saved whole or not at all: a statement whose balances do not reconcile, or a receipt that does not add up, is rejected with the reason.

## Tables

| Group | Table | Holds |
|---|---|---|
| People | `member`, `app_user` | Household members and sign-ins (argon2 password hashes) |
| Bank | `bank_account` | One per account, with how far its statements go |
| | `document` | Every uploaded PDF, its result and its text; the import log |
| | `category` | Where a transaction goes. `kind` is income, expense, savings_in, savings_out or transfer. Built-in ones carry a `key`, which is how the code finds them, so they can be renamed |
| | `merchant`, `rule` | Clean merchant names and the keyword rules that tag descriptions |
| | `bank_transaction` | One statement row: amount, balance, category, how it was categorised, review status |
| | `transaction_item` | Items entered by hand inside one payment, each with its own category |
| Receipts | `retailer`, `store` | Coles and its stores |
| | `product_category`, `product` | Group > category > subcategory, and each printed product name |
| | `invoice`, `invoice_item`, `invoice_discount` | A receipt, its lines and its deals. `invoice.bank_transaction_id` binds it to the payment |
| Planning | `recurring_bill`, `income_source`, `setting` | The bill schedule, regular pay, and settings such as the averages start date |

Money is `numeric(12,2)`. Expenses are negative on `bank_transaction`, as the bank prints them.

## How a transaction gets its category

1. **Rules**, in priority order; the first match wins. A rule matches a keyword in the description and can be limited to money in or out, a second keyword, or dates up to a cut-off.
2. **Money in with no rule** is a refund.
3. **Money out with no rule** is Uncategorised. If an Anthropic key is set, the AI suggests merchant, category and a rule keyword; the row is flagged for review.
4. **You**: confirming or correcting in Review saves a rule that is tried before the seeded ones.

## How a receipt binds to the bank

Same shop, same amount to the cent, posted on the purchase day or up to five days later. The card date the bank prints ("Value Date") is preferred, then the store number in the description. A receipt is linked, awaiting a statement, or not found in the bank. Only "awaiting" receipts count as provisional spending.

## The ledger

`services/ledger.py` builds one list of entries (bank rows, hand-entered items, provisional receipts) and derives every figure from it: totals, money flow, month by month, categories, merchants, run-rate, bills, projections, savings and one-time costs. Change a rule there and every page follows.

## Starting data

`seed` adds what every household gets: the built-in categories, tagging rules for national chains and the Coles product catalogue. A household's own people, accounts, rules, bills and settings come from an optional file, `data/household.json` (see `household.example.json`), or are entered in the app. Nothing about one household is in the code.

## Frontend

Vue 3 with a UI kit copied into `frontend/src/components/ui`. Three changes to the kit for MetroGoose: `SankeyChart` is added, `FileDrop` hands back the real file, and the names in its examples and storage keys were made neutral. Pages load through `lib/api.js` (cookie session, readable errors) and `composables/useLoad.js`.
