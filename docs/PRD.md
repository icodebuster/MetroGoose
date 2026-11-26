# MetroGoose - Product requirements

What MetroGoose does, feature by feature, as it is built. Every statement here describes behaviour in the code. Things that are not built, and gaps in what is, are listed in [section 15](#15-not-built).

The code holds nothing about any particular household. A household's own people, accounts, rules, bills and amounts live in its database, and optionally in a private household file (section 13.6).

## Contents

1. [Product summary](#1-product-summary)
2. [Users and access](#2-users-and-access)
3. [Concepts](#3-concepts)
4. [Household rules](#4-household-rules)
5. [App shell and shared behaviour](#5-app-shell-and-shared-behaviour)
6. [Pages](#6-pages)
7. [Importing PDFs](#7-importing-pdfs)
8. [Categorising bank transactions](#8-categorising-bank-transactions)
9. [Receipts](#9-receipts)
10. [How every figure is worked out](#10-how-every-figure-is-worked-out)
11. [Data model](#11-data-model)
12. [API](#12-api)
13. [Starting data](#13-starting-data)
14. [Running, settings, security and tests](#14-running-settings-security-and-tests)
15. [Not built](#15-not-built), and [known gaps](#151-known-gaps-in-what-is-built)
16. [What limits who can use it](#16-what-limits-who-can-use-it)

---

## 1. Product summary

MetroGoose shows a household where its money comes from and where it goes.

- **Input:** CommBank transaction listing PDFs and Coles in-store receipt PDFs, uploaded in the browser or imported from a folder.
- **Processing:** each PDF is recognised, read, checked that it adds up, categorised and saved. A file is saved whole or not at all.
- **Output:** a web app with four areas.

| Area | What it answers |
|---|---|
| Money | What came in, what went out, to which category and merchant, and what is in each account |
| Planning | What a normal week costs, which bills are due or missed, and where the balance will be in the coming months |
| Coles spending | What was bought, item by item, at what price and with what discount |
| Data | Getting PDFs in, and confirming anything that was categorised automatically |

Settings covers categories, tagging rules, household members, bank accounts and sign-ins.

**Built for:** one household per install, in Australian dollars. The time zone receipts are read in is a setting (`TIMEZONE`, `Australia/Sydney` by default).

**A new install starts empty** and is set up in the app, guided by a checklist on the Overview (section 6.2). It can also be loaded from a household file (section 13.6).

**Supported documents:** CommBank transaction listings (NetBank statement layout and the CommBank app export layout) and Coles in-store receipts. Anything else is rejected with a message.

---

## 2. Users and access

- Every page except the sign-in page needs a signed-in user. Every API endpoint except `/api/auth/login`, `/api/auth/logout` and `/api/health` needs a valid session.
- There is one level of access. Any signed-in user can see and change everything, including other users.
- A **user** (a sign-in) is separate from a **member** (a person in the household who owns bank accounts). A user can be linked to a member.

### Sign-in and sessions

| Requirement | Behaviour |
|---|---|
| Sign in | Email and password. The email is trimmed and lower-cased before lookup |
| Wrong details | One message for a wrong email, a wrong password or a deactivated user: "That email and password do not match." |
| Session | A signed token in an http-only cookie named `mg_session`, `SameSite=Lax`, path `/`. Page scripts cannot read it and nothing is stored in the browser |
| Session length | `SESSION_HOURS`, 168 hours (7 days) by default |
| HTTPS | `COOKIE_SECURE=true` makes the cookie travel over HTTPS only |
| Expired or missing session | The API answers 401 "Sign in to continue." The app forgets the user and opens the sign-in page, keeping the page the user was on |
| Sign out | Clears the cookie |
| Passwords | Stored as argon2 hashes. At least 10 characters, at most 200 |
| Change own password | Needs the current password. A wrong one gives "The current password is not right." |
| Last sign-in | The time of each successful sign-in is recorded on the user |
| Deactivated user | Cannot sign in, and an existing session stops working |

The first users are created by `seed` from `SEED_USERS` and `SEED_PASSWORD`. A password can also be reset from the command line with `set-password`.

---

## 3. Concepts

| Term | Meaning |
|---|---|
| Member | A person in the household. Owns bank accounts and receipts |
| Bank account | One CommBank account, identified by its last 4 digits. Belongs to a member |
| Coverage | The first and last day an account's loaded statements cover (`covered_from`, `covered_to`). An account is "behind" when its coverage ends before the latest account's |
| Document | One uploaded PDF and what happened to it. The list of documents is the import history |
| Bank transaction | One row of a statement: date, description, amount, running balance. Money out is negative, as the bank prints it |
| Category | Where a transaction goes, for example Groceries or Rent. Each has a kind |
| Built-in category | One of the 18 categories every install has. The code finds each by a fixed key (`groceries`, `salary`, `uncategorised`), so a household can rename it. It cannot be deleted |
| Kind, or flow | Which side of the ledger a category is on: `income`, `expense`, `savings_in`, `savings_out` or `transfer`. Copied onto each transaction |
| Nature | How a cost behaves: `fixed`, `variable`, `one_time`, `recurring`, `savings` or `transfer`. Only `fixed`, `variable` and `one_time` can be chosen for expenses |
| Frequency | How often a payment usually happens: Weekly, Fortnightly, Monthly, Quarterly, Termly, Yearly, Ad hoc or One-off. A label only |
| Subcategory | A short free-text label inside a category, for example "Phone - Telstra". Defaults to the merchant name |
| Merchant | The clean name of whoever is on the other side of a transaction, for example "Coles" |
| Rule | A keyword that, when found in a bank description, sets the merchant, category, subcategory, nature and frequency |
| Categorised by | How a transaction or product got its category: `rule`, `ai`, `user` or `none` (products also `seed`) |
| Review status | `ok` or `needs_review`. Anything set by the AI, or not recognised, needs review |
| Item breakdown | Items a user lists by hand inside one payment, each with its own category |
| Receipt, or invoice | One Coles receipt, with its item lines and its deal lines |
| Product | One printed receipt name and pack size, with an everyday name, a brand and a product category |
| Product category | Group > category > subcategory for things bought, for example Food & groceries > Pantry > Baking. Separate from bank categories |
| Match status | Whether a receipt is `linked` to its bank payment, `awaiting_statement` or has `no_bank_match` |
| Provisional | Spending counted from a receipt because the statement that would show its payment is not loaded yet |
| Ledger entry | One line in the list every figure is built from: a bank transaction, one item of a broken-down payment, or a provisional receipt |
| Recurring bill | A bill expected on a schedule: every so many days, monthly or quarterly |
| Income source | Regular pay, used for the weekly run-rate and projections |
| Averages start date | The day weekly averages start from (`average_from`) |

---

## 4. Rules that hold everywhere

These hold on every page. They are carried by category kinds, natures and settings, not by names, so they work whatever a household calls its categories.

1. **Savings brought in from elsewhere are money in, never income.** They have their own kind (`savings_in`), and savings sent out have `savings_out`.
2. **Transfers between the household's own accounts are left out of every total.** They carry the kind `transfer`.
3. **One-time costs are kept out of averages and projections.** A category can have the nature `one_time`, and any single payment can be marked one-time. They still count in total expenses.
4. **A rule can have an end date.** For example, a household that has just moved can send payments to a furniture shop to a one-time category up to a date, after which the same shop falls to its everyday category.
5. **Averages start on the averages start date.** Until one is chosen, they run from the first day loaded. Each account is averaged over the weeks its own statements cover from that date.
6. **A receipt newer than the bank data counts as provisional grocery spending.** When the statement arrives and links to it, the bank row carries the money and the receipt carries the detail. It is never counted twice, and it is left out of weekly averages.
7. **Money in that no rule recognises is a refund.** Money out that no rule recognises is uncategorised and waits in Review.
8. **A user's choice beats the starter rules.** A rule saved from a confirmation or correction is tried before all existing rules.

---

## 5. App shell and shared behaviour

### 5.1 Layout

Every page except sign-in sits inside the same shell: a sidebar on the left, a bar across the top, and the page.

**Sidebar**

| Element | Behaviour |
|---|---|
| Logo and "MetroGoose" | Opens the Overview |
| Groups | Money, Planning, Coles spending, Data, Settings. A heading folds or unfolds its group. A folded group holding the current page shows a dot |
| Items | The current page is highlighted. Detail pages highlight their list: a category or merchant highlights Expenses, a receipt highlights Invoices |
| Review badge | The live number of things waiting in Review, in red. "99+" above 99. Hidden at zero |
| Collapse | Shrinks the sidebar to icons only. Hovering an icon shows its name |
| Resize | Drag the right edge between 200 and 380 pixels. Double-click resets it |
| On a phone | The sidebar is hidden. A menu button in the top bar opens it as a panel over the page |

**Top bar**

| Element | Behaviour |
|---|---|
| Title | "`<Group>` / `<Page>`" |
| Appearance | Light, Dark or System. System follows the device and changes with it |
| Account menu | The user's name and email, "Household settings", and "Sign out" |

There is no search box, notification list or keyboard shortcut in the shell.

**Remembered in the browser**

| What | How long |
|---|---|
| Sidebar width, collapsed state and folded groups | Until cleared |
| Light, dark or system | Until cleared |
| Saved table views | Until cleared |
| The chosen period and account | Until the browser tab is closed |
| Cost estimator edits | Until the browser tab is closed |

None of this is stored on the server or tied to a user, and it is not cleared at sign-out.

### 5.2 Sign-in page

| Element | Behaviour |
|---|---|
| Email | Must look like an email: "Enter your email address" |
| Password | Must not be empty: "Enter your password" |
| "Sign in" | Enter in either field also submits |
| Wrong details | "Sign-in failed: That email and password do not match." The password field is cleared |
| Server down | "The server is not answering" |
| Arriving from another page | "Sign in to continue: Your session ended. Sign in to pick up where you left off." After signing in, the user lands on the page they asked for. Only addresses inside the app are followed |

The page says accounts are set up for the household and passwords are changed in Settings. There is no sign-up and no forgotten-password link.

### 5.3 Period and account filter

One choice shared by every page that shows it. Changing it on one page changes it on all.

| Element | Behaviour |
|---|---|
| Date range | "All dates" by default. A custom range can be picked on a calendar, limited to the dates the statements cover |
| Quick picks | "This month", "Last month", "Since `<averages start date>`", "Everything loaded". They end at the last day any statement covers, not at today's date |
| Account | "All accounts", or one member's account. Shown when there are at least two accounts |
| "Clear" | Appears when anything is set |
| Coverage | On the right: how far each account's statements go. A "Coverage differs" badge appears when one account is behind, explaining that recent weeks are missing some of that account's spending |

**Pages that use it:** Overview, Income, Expenses, Expense category, Merchant, Transactions, Savings and one-time costs.

**Pages that do not:** Accounts, Run-rate, Bills and projections, Cost estimator, all Coles spending pages (they have their own filters), Import, Review and Settings.

### 5.4 Page states

| State | What the user sees |
|---|---|
| Loading for the first time | Placeholder tiles and a placeholder table |
| Failed to load | "This page did not load", the reason, and "Try again" |
| Reloading | The figures dim until the new ones arrive |
| Failed to reload | "Could not refresh", the reason, and "Showing the last figures loaded." The old figures stay |
| Cannot reach the server | "The server could not be reached. Check that the backend is running." |

### 5.5 Tables

Most tables share these features:

| Feature | Behaviour |
|---|---|
| Search | Finds text anywhere in the row, ignoring case |
| Views | Chips above the table, each with a live count. Built-in views differ per table |
| Saved views | "Save view" or "Add view" keeps the current search and filters as a named chip, in this browser. Sort order and hidden columns are not saved |
| Filters | Chips with one or more values to tick |
| Sort | Select a column heading; select again to reverse. Empty values go last |
| Columns | Show or hide columns |
| Export | CSV of every row that matches, not only the page shown, with the visible columns |
| Paging | "Showing 1-25 of 240" with Previous and Next. The page size is fixed per table |

Charts that carry a table can switch between "Chart" and "Table" and export the table as CSV.

### 5.6 Feedback

- **Toasts** at the bottom of the screen confirm an action or show an error. They go away after 3.5 seconds.
- **Document viewer.** The original PDF of every imported statement and receipt is kept, and opens in a viewer over the page wherever the document is mentioned: the Invoices list, a single invoice, the import history, the statements list on Accounts, and the transaction panel. The viewer shows the file name and a line about it, with buttons to open it in a new browser tab, download it and close. Opened from a list, it steps through the other files in that list with previous and next. A PDF can only be opened by a signed-in user.
- **Confirm dialogs** ask before deleting. The confirm button is red for a delete.
- **Formats:** Australian dollars as "$1,234.56"; dates as "26 Nov 2026"; months as "Nov 2026". A missing amount shows "-". Money in is green and carries a "+".

### 5.7 Transaction panel

One bank transaction, opened as a panel on the right from Transactions, Review, and any list of payments. It is where a transaction is recategorised, remembered as a rule, or broken down.

**Top:** the amount, the kind (Income, Expense, Savings in, Savings out, Internal transfer), the badges "Needs review", "N items" and "Receipt linked", and the bank's description exactly as printed.

**Review notice,** when the transaction needs review:

- Suggested by AI: "Suggested by AI - please check", the AI's reason and confidence, and "Confirm as is".
- Not recognised: "Not recognised yet", with a prompt to pick a category and switch on "Remember".

**Category**

| Field | Behaviour |
|---|---|
| Category | Required. Money in offers income, savings-in and transfer categories. Money out offers expense, savings-out and transfer categories |
| Label | The subcategory. Empty means the merchant name |
| Merchant | The clean name this payment is grouped under |
| Kind of cost | Variable, Fixed or One-time. Shown for expenses only |
| Note | Free text |
| "Remember this for future statements" | Saves a rule. A text box appears, filled with the AI's suggested keyword when there is one. The text must be at least 3 characters and appear in the description |

"Save category" saves and marks the transaction reviewed. The message says when the answer was remembered as a rule, and how many similar transactions were updated too. "Undo changes" puts the form back.

**What was bought,** for an expense with no receipt: a grid of items, each with a name, an expense category, an optional label and an amount.

| Element | Behaviour |
|---|---|
| Status line | "All $481.86 is assigned", or "$120.00 of $481.86 is not assigned and stays in Shopping", or a warning when the items add up to more than was paid |
| "Put the rest on a line" | Adds the unassigned amount as an item |
| "Save breakdown" | Enabled when every item is complete and the total does not exceed the payment |
| "Clear" | Asks first, then puts the whole amount back in the payment's category |

**Receipt for this payment,** when a receipt is linked, replaces the item grid: the receipt's lines with category and amount, "View PDF" for the original receipt, and "Open receipt".

**Details:** posted date, the day the card was used, balance after, kind of cost and frequency, who categorised it (a rule, AI suggestion, you, or nobody yet), and "View the PDF", which opens the statement the row came from in the document viewer.

---

## 6. Pages

### 6.1 Page map

The browser tab title is "`<page title>` - MetroGoose". Opening `/settings` goes to `/settings/categories`. Any unknown address shows "Page not found".

| Sidebar group | Page | Address | Shows |
|---|---|---|---|
| | Sign in | `/login` | Email and password |
| Money | Overview | `/` | Headline totals, the money-flow chart, months, top categories and merchants, alerts |
| | Income | `/income` | Money in by source and month |
| | Expenses | `/expenses` | Money out by category and merchant |
| | Expense category | `/expenses/categories/:id` | One category in detail. Reached from Expenses |
| | Merchant | `/merchants/:id` | One merchant in detail. Reached from Expenses |
| | Transactions | `/transactions` | Every bank transaction |
| | Accounts | `/accounts` | Bank accounts, balances and coverage |
| Planning | Run-rate | `/run-rate` | What a normal week costs against regular income |
| | Bills and projections | `/bills` | Bill schedule, what is due, what was missed, balance projection |
| | Cost estimator | `/estimator` | What-if on the weekly costs |
| | Savings and one-time costs | `/savings` | Savings brought over, and one-time costs |
| Coles spending | Overview | `/spending` | Headline receipt totals, spend over time, top categories and products |
| | Invoices | `/spending/invoices` | One row per receipt |
| | Invoice | `/spending/invoices/:id` | One receipt in full. Reached from Invoices |
| | Products | `/spending/products` | Everything bought, with price history |
| | Categories | `/spending/categories` | Spend by product group, category and subcategory |
| Data | Import | `/import` | Upload PDFs and see the import history |
| | Review | `/review` | Everything waiting for a person to confirm. The sidebar shows a live count |
| Settings | Categories and rules | `/settings/categories` | Bank categories and tagging rules |
| | Household | `/settings/household` | Members, accounts, sign-ins, general settings |

### 6.2 Money pages

All use the period and account filter, except Accounts.

#### Overview (`/`)

Where the money came from and where it went, with what needs attention on top. Header button: "Import PDFs".

**"Set up your household" checklist,** shown above everything else until the five required steps are done. It shows progress ("1 of 5") and opens the next step with a button to the right page. It ticks a step off by looking at what the install holds, not at what was clicked.

| Step | Done when | Opens |
|---|---|---|
| Add the people in the household | There is at least one member | Household |
| Add your bank accounts | There is at least one account | Household |
| Import a bank statement | One statement is imported | Import |
| Add regular income | There is an income source | Bills and projections |
| Add rent and regular bills | There is a bill | Bills and projections |
| Choose where averages start (optional) | The date is saved | Household |
| Import a Coles receipt (optional) | One receipt is imported | Import |
| Switch on AI categorisation (optional) | A key is set | Household |

**Alerts,** shown only when relevant:

| Alert | Says | Button |
|---|---|---|
| Items to review | How many transactions and products were categorised automatically | "Open review" |
| Bills may have been missed | Each bill, its amount and when it was expected | "Bills" |
| Receipts waiting for a bank statement | How many, and the amount counted as provisional spending | "Upload statement" |

**Tiles,** each a link:

| Tile | Figure | Under it | Opens |
|---|---|---|---|
| Money in | Income plus savings in | The earned part and the savings part | Income |
| Money out | Expenses plus savings out | The living part and the one-time part | Expenses |
| Income less living costs | Income minus living costs, green or red | "Savings and one-time costs left out" | Run-rate |
| In the bank now | The sum of the account balances | Each member's balance | Accounts |

**Money flow:** the three-column flow chart (section 10.3). Sources on the left, the household accounts in the middle, where it went on the right. Ribbons are as thick as the amount. Can be shown as a table (From, To, Amount) and exported.

**Where it went:** the 8 largest categories with their share, number of payments and any amount awaiting a statement. Selecting one opens that category. Button: "All expenses".

**Who it went to:** the 8 largest merchants with number of payments and categories. Selecting one opens that merchant. Button: "All merchants".

**Month by month:** columns for Income, Living costs and One-time costs per month. The table view adds Savings in, Savings sent back and Kept.

#### Income (`/income`)

Every dollar that came in, by source and month, with earned income kept apart from savings.

The Salary and Savings tiles, and the chart, carry the household's own names for those two built-in categories.

**Tiles**

| Tile | Figure | Under it |
|---|---|---|
| Total money in | Income plus savings in | "Income plus savings" |
| Salary | The Salary category | "12 pays from `<source>`" |
| Savings brought in | Savings in. Opens Savings | "Your own money, never counted as income" |
| Refunds and other | Income that is not salary | "Money back from shops" |

**Money in by month:** stacked columns for Salary, Savings brought in, and Refunds and other. Table view and export.

**Sources:** one row per source with its type, number of payments, last received and total. Selecting a source opens its merchant page.

**Every payment in:** the payments table below.

**The payments table** is shared by Income, Expense category and Merchant:

| Column | Shows |
|---|---|
| Date | Date |
| Description | The bank description, with an "Item" badge for an item of a broken-down payment and "Awaiting statement" for a provisional receipt |
| Merchant | Merchant |
| Category | Category, with the label under it |
| Account | Whose account |
| Amount | Signed |

25 a page, newest first, with search, columns, export, and a row count and total. Selecting a row opens the transaction panel, or the receipt for a provisional row.

#### Expenses (`/expenses`)

Where the money went, by category or by merchant.

**Tiles**

| Tile | Figure | Opens |
|---|---|---|
| Total spent | All expenses, with the number of categories | |
| Living costs | Expenses that are not one-time | Run-rate |
| One-time costs | One-time expenses | Savings and one-time costs |
| Awaiting statement | Provisional receipt spending | Review |

**Spending by month:** stacked columns for the five largest categories, the rest grouped as "Other". Table view and export.

**"By category" tab,** 50 rows, largest first:

| Column | Shows |
|---|---|
| Category | Name, with any amount awaiting a statement |
| Payments | Count |
| Share | A meter and percentage of all spending |
| One-time | The one-time part |
| Total | Amount |

A row expands to show its 8 largest labels and 8 largest merchants. Selecting a row opens the category. Search covers category, label and merchant names.

**"By merchant" tab,** 25 a page, largest first: Merchant, Category, Payments, Average, Last, Total. Selecting a row opens the merchant.

#### Expense category (`/expenses/categories/:id`)

One category. The heading is the category name and its description.

- **Tiles:** Spent (with number of payments), Share of all spending, One-time, Awaiting statement.
- **By month:** a column per month. Table view and export.
- **Labels:** the 10 largest labels inside the category.
- **Merchants:** the 10 largest. Selecting one opens it.
- **Payments:** the payments table, without the category column.

#### Merchant (`/merchants/:id`)

Everything paid to one merchant and what it was for. The heading is the merchant name, with its categories as badges.

- **Tiles:** Spent, Payments (with the first date), Average payment, Last payment.
- **By month:** a column per month.
- **What it was for:** a bar split by category. It follows the items entered on each payment when there are any. For a merchant without receipts, a prompt explains how to list several things inside one payment.
- **Labels:** the labels and items recorded against this merchant, with lines and totals.

**For a shop with receipts (Coles),** three more blocks:

| Block | Shows |
|---|---|
| What was bought | The 10 largest product groups from the receipts. Button: "Coles spending" |
| Receipts and bank | Receipts loaded, linked to a bank payment, awaiting a statement, not found in the bank, and the amount paid by card or cash |
| Receipts | The first 12 receipts with date, store, items, paid and match status. A link to all of them |

- **Payments:** the payments table, without the merchant column.

#### Transactions (`/transactions`)

Every row from the bank statements. Header button: "Import statement".

**Tiles**

| Tile | Figure |
|---|---|
| Rows shown | Rows after the view, search and filters, "of N in this period" |
| Money in | Money in among the rows shown, transfers left out |
| Money out | Money out among the rows shown, transfers left out |
| Needs review | Rows needing review in the period. Opens Review |

**Views:** All, Money in, Money out, Needs review, Broken down, Receipt linked, Internal transfers.

**Filters:** Category; Kind (Fixed, Variable, One-time, Recurring, Savings, Transfer); Type (Income, Expense, Savings in, Savings out, Internal transfer).

**Table,** 50 a page, newest first:

| Column | Shows |
|---|---|
| Date | Posted date |
| Description | Merchant, with the bank description under it, and badges "Review", "N items" and "Receipt" |
| Category | Category, with the label under it |
| Account | Whose account |
| Amount | Signed, green for money in |
| Balance | Running balance |

Search covers description, merchant, category, label and note. Selecting a row opens the transaction panel (section 5.7). Columns, saved views and export are available.

#### Accounts (`/accounts`)

Each bank account, its balance and its statements. Header buttons: "Manage accounts" and "Import a statement".

- **Alert** when an account is behind: whose statements end earlier, and to what date each account is loaded.
- **One card per account:** owner and bank, account type, a badge (Up to date, Behind, or No statements), the balance, "Closing balance on `<date>`", account holder, BSB, the last 4 digits, the dates covered, and the number of transactions loaded. A link opens that member's transactions.
- **Combined balance:** the total of all accounts and a bar split by member. When an account is behind it notes that the balances are from different days.
- **Balance over time:** a line per account, the closing balance on each day with a transaction. Each line stops where that account's statements stop. Table view and export.

**Statements imported:** every statement PDF. Views: All statements, Imported, Rejected.

| Column | Shows |
|---|---|
| File | File name. A rejected file shows its reason |
| Account | Whose account |
| Period | Dates covered |
| New rows | "84 of 87" |
| Already loaded | Rows skipped |
| Imported | When, and by whom |
| | "View PDF", which opens the statement in the document viewer |

10 a page, latest period first, with search, saved views and export.

### 6.3 Planning pages

#### Run-rate (`/run-rate`)

What living costs against regular income (section 10.6). Header button: "Open the estimator".

**"Show amounts per":** Week, Fortnight, Month or Year. Every figure on the page follows it.

**Tiles**

| Tile | Figure | Under it |
|---|---|---|
| Regular income | From the income sources | The source's name |
| Fixed costs | From the bill schedule | "Rent and scheduled bills" |
| Variable costs | Averaged from real spending | "Average since `<date>`" |
| Left over, or Short by | Income minus fixed and variable, green or red | "After $X of living costs" |

**How these figures are worked out:** a notice stating the averages start date, how many weeks each account covers, and that one-time costs and receipts awaiting a statement are left out.

**Where the income goes:** a bar split into Fixed costs, Variable costs and Left over. A warning shows when costs are more than income.

**Largest lines:** the 10 largest cost lines, fixed in blue and variable in amber.

**Fixed costs table:** each bill, who pays it, how it is worked out, and the amount, with a total. A cost that is not on the bill schedule carries a "Not scheduled" badge. A link opens Bills and projections to edit amounts and dates.

**Variable costs table:** each category (opening its category page), a column per member, the three stores it is mostly spent at, and the amount, with a total.

**With and without shopping:** living costs and what is left from income, with everything, without the Shopping category, and the difference.

#### Bills and projections (`/bills`)

What is due, what looks missed, and where the balance is heading (sections 10.7 and 10.8). Header button: "Add bill".

**Tiles**

| Tile | Figure | Under it |
|---|---|---|
| Balance now | All accounts | The date the statements run to |
| Next bill | The amount of the next one due | Its name and date |
| Due in the next 30 days | The total | Number of payments |
| Projected for `<month>` | The balance at the end of the projection | The change from now, red when lower |

**Missed payments:** an alert listing each one, its amount and when it was expected, with the reminder that the list only knows what is in the statements loaded so far. When there are none: "No missed payments found".

**Projected balance:** a line from today's balance through each month end.

**Projection table:** one row per month with Paydays, Income, Rent (and number of payments), Bills, Variable, Net and Balance at month end.

**Upcoming bills:** every due date in the projection period. Views: All upcoming, Next 30 days, Rent, Estimated.

| Column | Shows |
|---|---|
| Due | Date, and "in 12 days" |
| Bill | Name, with an "Estimated" badge |
| Paid by | Who |
| Schedule | "Every 14 days", "Quarterly", or "Monthly, around day 10" |
| Amount | Amount |

10 a page, with search, saved views and export.

**Bill schedule:** every bill with who pays it, the merchant, its schedule and amount ("Average of real bills" when no amount is set), and "Rent" and "Paused" badges. Each can be edited or deleted. Deleting asks first; past transactions are not touched.

**Regular income:** every income source with its schedule, who it is paid to and the amount of each pay. Each can be edited or deleted.

**Bill form**

| Field | Rule |
|---|---|
| Name | Required |
| Type | Bill or Rent |
| Paid by | A household member |
| Merchant on the statement | Optional. Pick an existing merchant or type a new one. It is how a missed payment is spotted and how an averaged amount is worked out |
| How often | Monthly, Quarterly, or Every N days |
| Day of the month | Monthly only, 1 to 31. Days after the 28th are treated as the 28th |
| Days between payments | Every N days only, 1 to 366 |
| Next due date, or a known payment date | Quarterly and Every N days |
| Amount | Required, except for monthly: leave empty to use the average of what the merchant really charged |
| Note | Optional |
| Active | Off pauses the bill: it leaves the run-rate and the projection |

**Income form:** name (required), paid to, amount of each pay (required, above zero), how often (Weekly, Fortnightly, Monthly), payday (weekly only, Monday to Sunday), and active.

#### Cost estimator (`/estimator`)

A what-if calculator that starts from the run-rate. Nothing is saved to the server; edits stay in the browser until the tab is closed.

- **"Enter and show amounts per":** Week, Fortnight, Month or Year.
- **Three cards:** Income, Fixed costs and Variable costs, each with its total. Every run-rate line is an editable amount. A changed line shows "Was $X" and a "Reset" link.
- **Add a line:** "Add income", "Add fixed cost" or "Add variable cost" adds a named line that can be removed.
- **Result:** Income, Fixed costs, Variable costs, Total costs and Left over (or Short by), per week, fortnight, month and year.
- **What is left:** the figure, how it compares with the averages, and a bar split into Fixed costs, Variable costs and Left over.
- **"Reset to averages"** puts every line back and removes added lines.

#### Savings and one-time costs (`/savings`)

Uses the period and account filter. Two tabs.

**Savings tab,** labelled with the household's name for its savings category ("Savings brought in" on a new install)

A notice explains that savings are shown as money in but kept out of income, the run-rate and the projections.

| Tile | Figure |
|---|---|
| Received | Savings in, with the number of transfers |
| Sent back | Savings out, with the number of transfers |
| Net brought over | Received less sent back |
| Spent on one-time costs | One-time costs in the same period |

- **One card per person** money came from or went to: received, sent back, net.
- **Transfers table,** 25 a page, newest first. Views: All transfers, Received, Sent back. Columns: Date, Person, Direction, Account, Bank description, Amount, Running net. Selecting a row opens the transaction.

**"One-time costs" tab**

A notice explains that one-time costs are real spending but do not repeat, so they are left out of the run-rate and the projections.

- **Tiles:** One-time costs (with number of payments), one tile for each of the two largest categories (opening that category), and Share of all spending.
- **One chart per category:** its 8 largest items.
- **Table,** 25 a page, largest first. Columns: Date, Paid to, Category, What, Account, Amount. Filter by category. Selecting a row opens the transaction.

### 6.4 Coles spending pages

All five pages read one dataset of every receipt, loaded once and kept while the app is open. It is loaded again after an import and after product or receipt changes in Review.

**Shared filter row** (on every spending page except a single invoice):

| Filter | Options | Default |
|---|---|---|
| Date range | Any range between the first and last receipt | All dates |
| Person | Household members. Shown only when there is more than one | Everyone |
| Store | Stores. Shown only when there is more than one | All stores |
| Category group | The product groups | All groups |

- "Clear filters" appears when any filter is set.
- The right side reads "1 Oct 2026 to 31 Oct 2026", or "All receipts: `<first>` to `<last>`".
- The filters carry across the spending pages. They are forgotten when the browser page is reloaded.
- With a group chosen, only receipts with at least one item in that group are kept.

**Shared states:** while loading, a skeleton. On failure, "The spending data did not load" with "Try again".

**How things are counted on these pages:**

| Term | Meaning |
|---|---|
| Spent | The sum of item net amounts (price minus deal discount) |
| Items, or units | A weighed line counts as 1; any other line counts its quantity |
| Lines | Item lines on receipts |
| Shelf price | The unit price, or the price per kilo for weighed items, before discounts |
| Essentials | Items whose product category is marked essential |

#### Coles spending overview (`/spending`)

Header button: "Import receipts".

**Tiles**

| Tile | Figure | Under it |
|---|---|---|
| Spent | Net spend in the filtered receipts | "12 shops, about $156 each" |
| Saved with deals | Deal discounts on items | What Coles printed as total savings, including specials. With a group filter: "Multi-buy and offer discounts" |
| Paid with Flybuys | Flybuys dollars redeemed | "Points used instead of money" or "No points used in this period" |
| Essentials | Essentials as a percentage of spend | "$X went on treats and extras" |

**Alert** when receipts are awaiting a statement: "N receipts are waiting for a bank statement", the amount counted as provisional spending, and "Import a statement".

**Spending over time:** a column chart, "Weekly" (weeks start on Monday) or "Monthly". Empty periods show as zero. The card can switch to a table and export it as CSV.

**Where the money goes:** a bar splitting Essentials from Treats and extras, then the 8 largest product categories with their share. Selecting one opens the Categories page on it. Link: "All categories".

**What you buy most:** the 8 everyday names with the most spend, each with how many times it was bought and its first two brands. All brands and sizes of an item count together. Selecting one opens Products on it. Link: "All products".

**Latest invoices:** the 5 most recent receipts with date and time, store, item count, match badge, total and discount. Link: "All invoices".

**Nothing to show:** "No spending matches these filters" with "Clear filters".

#### Invoices (`/spending/invoices`)

One row per receipt. Header button: "Import receipts".

**Tiles**, for the rows currently listed: Invoices (with the number of items), Total (or "Spent on `<group>`"), Saved with deals, Paid by card or cash ("After Flybuys points").

**Views:** All invoices, Linked to bank, Awaiting statement, Not found in bank. Each shows its count.

**Table**, 25 a page, newest first. Selecting a row opens the receipt.

| Column | Shows |
|---|---|
| Date | Purchase date and time |
| Store | Store name |
| Person | Whose receipt it is |
| Items | Units |
| Saved | Deal discounts |
| Total | Net spend |
| Paid | Amount paid, with "+ $X Flybuys" when points were used |
| Bank | Linked to bank, Awaiting statement, or Not found in bank |
| Receipt | "View" opens the original receipt PDF in the document viewer, and steps through the other receipts listed |

**Search:** store, person, or any product on the receipt by everyday name, printed text or brand ("Store or product, like milk").

**Also:** choose columns, save a view, export CSV.

#### Invoice (`/spending/invoices/:id`)

One receipt in full. The title is the purchase date; under it the time, store and whose receipt it is. A badge shows the match status. "View receipt" opens the original PDF in the document viewer. Previous and next buttons step through every receipt in date order.

**Item lines,** shown "As printed" or "By category" (grouped with a subtotal per category, largest first):

| Column | Shows |
|---|---|
| Item | Everyday name, brand and size, the printed text, a "Special" badge, a "GST" badge |
| Category | Product subcategory |
| Price | "0.742 kg @ $12.00/kg", "2 @ $3.50", or the unit price |
| Discount | The discount and its percentage |
| Paid | Net amount |

**Totals:** items before discounts, deal discounts, total, Flybuys points used, paid by card or cash, GST included, and total savings as printed.

**Bank:** the match status with a plain explanation, and a button: "View the bank transaction" when linked, or "Import a statement" when awaiting.

**Deals on this invoice:** each deal line, its amount, and which items it was applied to. When no deal price is printed it says the discount was given to the item above it.

**Invoice details:** invoice number, register and receipt numbers, store and store number, how it was bought, and the file name, which also opens the PDF.

Nothing on this page can be edited. An unknown receipt shows "That invoice is not in the data".

#### Products (`/spending/products`)

Everything bought at Coles.

**Mode:** "Everyday names" (one row per everyday name, all brands and sizes together) or "Exact products" (one row per printed name and size).

**Table**, 25 a page, largest spend first:

| Column | Shows |
|---|---|
| Name | The name, with brands and size or the number of products under it |
| Category | Product subcategory |
| Bought | Times bought |
| Last price | Shelf price of the most recent purchase, "/kg" for weighed items |
| Last bought | Date |
| Spent | Net spend |

**Search:** name, brand or printed receipt name. **Filter:** product category. **Also:** choose columns, export CSV.

**Selecting a row** opens a side panel:

- Spent, times bought, saved.
- **Price history:** for a single product bought at least twice, a line chart of the shelf price at each purchase ("Price each" or "Price per kg"). Bought once: "Bought once, at $X. A price history shows from the second purchase."
- For an everyday name covering several products: the list of those products, and a prompt to switch to Exact products for a price history.
- **Purchases:** every time it was bought, newest first, each linking to its receipt.

#### Coles categories (`/spending/categories`)

Spend by product group, category and subcategory. These are the receipt product categories, not the bank categories.

- **Essentials and extras:** a bar splitting the two.
- **Tree table:** groups open to categories, categories open to subcategories. Columns: Spent, Share of the total, Lines, Saved. Subcategories that are not essential carry an "Extra" badge. "Expand all" and "Collapse all".
- **Selecting a subcategory** shows what was bought in it: everyday names by spend with the number of purchases. Selecting a name opens Products on it.

### 6.5 Data pages

#### Import (`/import`)

**Upload PDFs**

| Element | Behaviour |
|---|---|
| Drop zone | Drag in or browse. PDF only, up to 20 MB each, up to 60 files. Statements and receipts can be mixed. The same file added twice is refused |
| "Import N files" | Uploads and saves |
| "Check first" | Reads the files and reports what would happen. Nothing is saved. The files stay queued so they can then be imported |

**How it works:** a short explanation of the checks on statements and receipts, and whether AI is on (with the model) or off (with how to switch it on).

**Result,** one entry per file, titled "Import result" or "Check result - nothing saved yet":

| Shown | Detail |
|---|---|
| Status | Imported, Already loaded, Not imported, or Looks good |
| Kind | Bank statement or Receipt |
| Message | From section 7.3. Red when not imported |
| Warnings | In amber |
| Counts | Categorised by AI, still uncategorised, new products, receipts linked to bank payments |
| Preview | On a check: the first 8 new rows with date, description, category and amount |

"Review N items" opens Review when the import left something to check.

**After an import** the history, the option lists, the Review count and the spending data are all refreshed.

**Import history:** every file ever uploaded. Views: All files, Bank statements, Receipts, Not imported.

| Column | Shows |
|---|---|
| File | File name, which opens the stored PDF in the document viewer, with the result message under it |
| Type | Kind, and the account |
| Result | Status |
| Period | The dates the file covers |
| New rows | New rows, and how many were already loaded |
| Imported | When, and by whom |

Search by file name, message or account. Choose columns, save a view, export CSV. The history is read-only.

#### Review (`/review`)

Everything waiting for a person. Three tabs with counts; the page opens on the first tab that has something in it.

**"Categorise N with AI"** appears when something is still uncategorised. It sends those transactions and products to the AI and lists the suggestions for confirmation. It is disabled when AI is off, and a notice explains how to switch AI on.

**Transactions tab:** transactions suggested by the AI or not recognised.

| Column | Shows |
|---|---|
| Date | Date and account |
| Description | Merchant, with the bank description under it |
| Suggested category | The category, an "AI 87%" confidence badge, and the AI's reason |
| Amount | Signed, green for money in |

- Tick rows and "Confirm N selected", or "Confirm all N suggestions". Rows still Uncategorised are left out.
- Confirming saves the AI's keyword as a rule each time.
- Selecting a row opens the transaction panel (section 5.7) to change the category, save a rule or break the payment down.

**Products tab:** products seen for the first time.

| Column | Shows |
|---|---|
| Printed on the receipt | The printed name and size |
| Everyday name | The name, with an "AI 87%" badge or "Not set" |
| Brand | Brand |
| Category | Group > category > subcategory |

- "Edit" sets the everyday name (required), brand and category (required). The same printed name in other pack sizes gets the same answer.
- Tick rows and "Confirm N selected", or "Confirm all".

**Receipts tab**

- **Not found in the bank:** receipts inside the period the statements cover with no payment of that amount. They are not counted as spending. "Find payment" lists unlinked expense payments from 2 days before to 10 days after the purchase that are at the same shop or of exactly the same amount, closest amount first, each with a "Link" button.
- **Awaiting a statement:** receipts newer than the bank data. They count as spending now and link on their own when the statement is uploaded. Button: "Upload statement".

After every action the queue and the sidebar count are refreshed.

### 6.6 Settings pages

#### Categories and rules (`/settings/categories`)

Two tabs.

**Categories tab**

Views: All categories, Expenses, Income, Savings and transfers, Added by us.

| Column | Shows |
|---|---|
| Category | Name in its colour, an "Added by us" badge for custom ones, and the description |
| Side | Income, Expense, Savings in, Savings out, or Internal transfer |
| Usual nature | Fixed, Variable, One-time and so on |
| Used | How many transactions and items use it |
| Rules | How many rules point to it |

Actions: "Add category", edit, delete. Every category can be renamed. Delete is disabled for built-in categories and for categories still in use. Search, choose columns, save a view, export CSV.

**Category form**

| Field | Rule |
|---|---|
| Name | Required. Built-in categories can be renamed |
| Side of the ledger | Expense or Income when adding. Cannot change afterwards |
| Colour | Teal, Violet, Amber, Blue, Orange, Green, Red or Gray, with a live preview |
| Usual nature | Expenses only: Variable, Fixed or One-time |
| Description | Optional. Also given to the AI, so it should say what belongs in the category |

**Rules tab**

A notice explains that rules are checked from the top and the first match wins.

Views: All rules, Ours, From AI, With an end date, Paused. Filters: Category, and Applies to (Money out, Money in, Either).

| Column | Shows |
|---|---|
| # | Order tried |
| Description contains | Keyword, second keyword, direction and end date |
| Merchant | Merchant |
| Category | Category and subcategory |
| Nature | Nature and frequency |
| From | Starter, Ours or AI |
| Active | A switch to pause or resume the rule |

Actions: "Add rule", edit, delete, pause, and "Re-apply rules" (section 8.5). Deleting a rule leaves already-tagged transactions as they are. Search, choose columns, save a view, export CSV.

**Rule form**

| Field | Rule |
|---|---|
| Description contains | Required, at least 3 characters |
| And also contains | Optional second keyword |
| Applies to | Money out (default), Money in, or Either |
| Only up to | Optional end date |
| Merchant | Required. Pick an existing merchant or type a new one |
| Category | Required. Picking one sets the nature to the category's usual nature |
| Subcategory | Optional. Empty means the merchant name |
| Nature | One of the natures |
| Frequency | One of the frequencies |
| Status | Active or Paused |

A new rule is tried before all existing ones.

#### Household (`/settings/household`)

Six cards.

| Card | Shows and does |
|---|---|
| General | "Averages start from" (required date), "Months to project" (1 to 12), "Receipts belong to" (a member), "Where the household lives" (optional town or region, given to the AI). "Save settings" is enabled once something changes |
| AI categoriser | On or Off, the model, what is and is not sent, and how to switch it on. Status only: the key is set in `.env` |
| Household members | Each member with full name and number of accounts. "Add member": name (required) and full name |
| Bank accounts | Each account with owner, bank and type, last 4 digits, the dates its statements cover, balance, and a "Behind" badge. "Add account": owner, last 4 digits, bank, account type |
| Sign-ins | Each sign-in with name, email, linked member, last signed in, and "You" or "Turned off" badges. "Add sign-in" and edit |
| Change my password | Current password, new password (at least 10 characters, with a strength meter), new password again |

**Sign-in form:** email, name shown, household member (optional), password (required when adding, optional when editing), and "Can sign in". The switch is disabled on the user's own sign-in. The form reminds that everyone who signs in sees the whole household's money.

---

## 7. Importing PDFs

### 7.1 Ways to import

| Way | Behaviour |
|---|---|
| Import page | Upload one or more PDFs. See the Import page in section 6.5 |
| "Check first" | The same upload as a dry run: everything is read and checked, nothing is saved, and the AI is not called |
| `make import` | Imports every PDF under `data/statements` and `data/receipts`, statements oldest first, then receipts |
| `python -m app.cli import FILE...` | Imports named files. `--dry-run` and `--no-ai` are available on both command-line imports |

### 7.2 Rules for every file

1. **Size and type.** A file over 20 MB is rejected: "This file is larger than 20 MB." A file that does not start with the PDF signature is rejected: "This is not a PDF file."
2. **Order.** In one upload, statements are imported first, oldest period first, then receipts. This lets each statement continue from the last and lets receipts link to their bank rows.
3. **One bad file never stops the others.** Each file gets its own result.
4. **Same file twice.** Files are identified by their SHA-256. A file already imported is reported as a duplicate: "This exact file was already imported on 5 Nov 2026."
5. **Text.** The PDF is turned into layout-preserving text with poppler (`pdftotext -layout`). If poppler is not installed, pdfplumber is used. A damaged or password-protected PDF is rejected: "Could not read this PDF (...)."
6. **Recognition.** The first 4,000 characters decide the kind: a Coles receipt, a CommBank statement, or unknown. Unknown is rejected: "This is not a CommBank transaction listing or a Coles receipt. Other formats are not supported yet."
7. **All or nothing.** A file that fails any check is rejected with the reason and nothing from it is saved.
8. **Rejected files are remembered.** A rejected file is listed in the import history with its reason and extracted text. Uploading it again later, after the cause is fixed, imports it and replaces the rejected entry.
9. **Storage.** An imported PDF is kept under `data/statements` or `data/receipts/coles`. A different file with the same name gets a short hash added to its name. The extracted text is kept in the database.
10. **After every import,** every unlinked receipt is matched against bank transactions again.

### 7.3 Result of each file

| Status | Meaning |
|---|---|
| `imported` | Saved |
| `duplicate` | This exact file was imported before |
| `rejected` | Failed a check. The message says why |
| `preview` | Dry run: what would have happened |

Each result also carries: kind, message, account, period, rows in the file, new rows, rows already loaded, uncategorised rows, AI suggestions, new products, receipts linked, opening and closing balance (statements), total (receipts), warnings, and a preview of the rows.

Message for a statement: "Alex, 01 Oct 2026 to 31 Oct 2026: 84 new transactions, 3 already loaded, 2 uncategorised. Closing balance $1,234.56."
Message for a receipt: "Coles Example Shopping Centre, 14 Nov 2026: 23 items, $187.40, 2 new products to review."

### 7.4 Reading a CommBank statement

Both layouts CommBank produces are read:

| Layout | Order | Money format |
|---|---|---|
| NetBank statement | Oldest first | `-$25.00` |
| CommBank app transaction export | Newest first, reordered to oldest first | `$-25.00` |

From the header: account number (last 4 digits are kept), BSB, account name, account type, and the period. If no period is printed, the first and last row dates are used.

From each row: date, description, amount, running balance. Also:

- **Continuation lines** under a row (the payee's reference, such as "Home Expense") are added to the description.
- **Value date,** the day the card was used, is captured when printed. It is used later to match receipts.
- The opening balance is worked out from the first row; the closing balance is the last row's balance.

### 7.5 Checks on a statement

| Check | If it fails |
|---|---|
| The file has transactions | Rejected: "No transactions found. Download the transaction listing PDF from NetBank or the CommBank app." |
| The account is known, by its last 4 digits | Rejected: "Unknown account ending 1234. Add it under Settings > Household, then upload again." |
| Every row's balance equals the previous balance plus its amount | Rejected: "The running balance does not reconcile at N row(s), first on ... Nothing was imported." |
| The new rows continue from the ledger: last loaded balance plus the new rows equals the statement's closing balance | Rejected: "Ledger balance $X plus the new rows gives $Y, but the statement closes at $Z. A statement in between is probably missing. Nothing was imported." |
| New rows are dated before the latest row already loaded | Imported, with a warning to check for a gap in earlier statements |

**Overlapping statements.** A row is "already loaded" when the same account already has a row with the same date and amount. Two genuine payments of the same amount on the same day are both kept, because matches are counted one for one.

**After a statement is saved:**

- Each new row is categorised (section 8).
- The account's holder name and BSB are filled in if empty, its account type is updated, and its coverage is extended.

### 7.6 Reading a Coles receipt

From the header and footer: store number and name, phone, date and time, register and receipt numbers, the 20-digit invoice number, the item count and total ("Total for N items"), GST included, total savings, and how it was paid.

| Printed line | What is read |
|---|---|
| Item line | Description, optional pack size, amount. A leading `*` marks an item on special; `%` marks an item with GST |
| `2 @ $3.50 EACH` under an item | Quantity and unit price |
| `0.742 kg NET @ $12.00/kg` under an item | Weight and price per kilo |
| A line ending in `-$2.00` | A deal or discount |
| `EFT`, `CASH`, `Flybuys value redeemed` | Payment method (Card or Cash) and Flybuys dollars redeemed |

Pack sizes understood: GRAM, KG, ML, LITRE, EACH, PACK, PAIR, BUNCH, SHEET, METRE and PERKG (sold by weight).

Amount paid is the total minus any Flybuys redeemed.

### 7.7 Sharing discounts across items

Each deal line is attached to the item lines it belongs to:

1. **A multi-buy** ("2 FOR $5") looks back over up to 15 lines above it, only at items in the same product category as the line directly above. It picks the set of lines, always including the line directly above, whose prices minus the discount equal the deal price. Whole deals are tried first, then a single item at its share of the deal.
2. **Any other offer,** or a multi-buy with no exact fit, goes to the line directly above.
3. The discount is split across the chosen lines in proportion to their prices, to the cent.

Each item line then has a discount amount, a discount percentage, the deal text, a net amount (price minus discount) and its GST (one eleventh of the net amount for GST items). Each deal is stored as MULTIBUY or OFFER with the lines it was shared across.

### 7.8 Checks on a receipt

| Check | If it fails |
|---|---|
| Store, date, register and total lines are present | Rejected: "This does not look like a Coles in-store receipt..." |
| Every line between the header and the total can be read | Rejected: "Could not read receipt line: ..." |
| Not already loaded (same store and invoice number) | Rejected: "Receipt 1234 from Coles ... on ... is already loaded." |
| Item net amounts add up to the printed total | Rejected: "This receipt does not add up, so it was not saved." with the detail |
| Items minus discounts equals the printed total | Same |
| Units counted equal the printed item count | Same |
| Quantity times unit price equals the line amount | Same |

**After a receipt is saved:**

- A store not seen before is created from the printed store number and name.
- Each line is matched to a product by its printed name and pack size (section 9.1).
- The receipt is given to the member named in the "receipts belong to" setting, or to the first member until it is set. With no members at all the receipt is rejected: "Add a household member under Settings > Household first, so the receipt has an owner."
- It is matched against bank transactions (section 9.3).

### 7.9 Import history

Every document is listed, newest first, with: kind, file name, status, message, account, period, rows in the file, new rows, rows already loaded, size, who uploaded it and when. The original PDF of an imported document can be opened.

---

## 8. Categorising bank transactions

A transaction gets its merchant, category, subcategory, nature and frequency in this order.

### 8.1 Rules

Rules are tried in priority order, lowest number first. The first rule that matches wins.

A rule matches when:

| Condition | Detail |
|---|---|
| Keyword | Found anywhere in the description, ignoring case. At least 3 characters |
| Second keyword (optional) | Also found in the description |
| Direction | `any`, `credit` (money in only) or `debit` (money out only) |
| Valid to (optional) | The transaction is dated on or before this day |
| Active | Inactive rules are skipped |

A matching rule sets the merchant, category, subcategory (the merchant name when the rule has none), nature and frequency. The transaction is marked categorised by `rule` and needs no review.

Each rule has a source: `seed` (came with the app), `user` (saved by a person) or `ai` (proposed by the AI and confirmed).

### 8.2 No rule matches

| Transaction | Result |
|---|---|
| Money in | Category Refunds. No review needed |
| Money out | Category Uncategorised, categorised by `none`, needs review. Sent to the AI if it is on |

If a rule's keyword was found but its direction or date did not fit, that rule's merchant is still used as the merchant name.

### 8.3 AI suggestions

The AI is used only for money-out transactions no rule matches. See section 8.6 for what it is sent.

For each one it returns a merchant, a rule keyword, a category, a subcategory, a nature, a frequency, a confidence from 0 to 1 and a one-sentence reason. A suggestion is applied only when:

- the category is one of the household's income or expense categories. The AI cannot choose savings or transfer categories;
- the category's direction fits the transaction.

An applied suggestion marks the transaction categorised by `ai` and needing review, with the confidence and reason kept. The suggested keyword is kept only if it really appears in the description. It is offered in Review as the rule to save.

### 8.4 Changes by a person

Opening a transaction lets a user change:

| Field | Rule |
|---|---|
| Category | Must fit the direction: an expense category cannot go on money in, nor an income category on money out. Changing category sets the nature to the category's default unless a nature is also chosen |
| Subcategory | Free text, up to 160 characters |
| Nature | One of the natures |
| Frequency | One of the frequencies |
| Merchant | By name. A merchant that does not exist is created |
| Note | Free text, up to 500 characters. A note alone does not mark the transaction as changed |
| Confirm | Marks it reviewed without changing anything |

Any change marks the transaction categorised by `user` and reviewed. Rules never overwrite a transaction set by a user.

### 8.5 Saving a rule from a transaction

When changing a transaction, a user can save the answer as a rule:

- The keyword must be text that appears in that transaction's description, at least 3 characters. If none is typed, the AI's suggested keyword is used.
- The rule's direction is taken from the transaction: money in or money out.
- The rule goes ahead of every existing rule. If an open-ended rule with the same keyword and direction already exists, it is updated instead.
- **Apply to similar** (on by default): every other transaction in the same direction whose description contains the keyword, and that was not set by a user, is given the same merchant, category, subcategory, nature and frequency. The response says how many were changed.

**Re-run the rules.** From Settings, every transaction categorised by `rule` or `none` can be run through the rules again. Transactions set by a user or by the AI are left alone. A transaction that no longer matches any rule goes back to Uncategorised and into Review.

### 8.6 AI categorisation

| Requirement | Behaviour |
|---|---|
| Switching on | Set `ANTHROPIC_API_KEY`. Without a key the app works the same and unknown rows wait in Review as Uncategorised |
| Model | `ANTHROPIC_MODEL`, `claude-opus-5-5` by default |
| When it runs | During an import for new unknown rows and new products; on demand from Review ("Categorise with AI"); and from `make categorise` |
| Sent for a transaction | The description text, and whether it was money in or money out. Plus the household's category names and descriptions, and the town or region if one is set under Household |
| Sent for a product | The printed receipt name and pack size. Plus the product category list and up to 60 examples from the household's own catalogue |
| Never sent | Amounts, balances, account numbers, dates or whole statements |
| Batches | 60 items per request |
| Answer format | Structured output checked against a schema, so the category is always one from the list |
| Review | Every suggestion is applied and flagged for review. Nothing from the AI is final until a person confirms it |
| Failure | Never stops an import. The rows stay uncategorised and the import result carries a warning |

Messages shown when the AI cannot help: key missing, key rejected, key not allowed to use the model, unknown model, rate limit reached, API error with its status, cannot reach the API, the AI declined, the answer was cut off, the answer could not be read.

### 8.7 Item breakdown: one payment, several things

A payment to Amazon, Kmart or Temu often covers several items. A user can list them inside the transaction:

| Rule | Behaviour |
|---|---|
| Each item has | A description (required, up to 200 characters), an amount greater than zero, an expense category, and an optional subcategory |
| Total | The items may add up to less than the payment, never more: "The items add up to $X, more than the $Y paid." |
| Remainder | Anything not assigned stays in the payment's own category |
| Only expenses | "Only expenses can be broken down into items." |
| Not with a receipt | A payment linked to a receipt cannot be broken down: the receipt already lists what was bought |
| Saving | Replaces any earlier breakdown. Saving an empty list clears it |
| Effect | Category totals follow the items. The merchant's page still shows the full payment |

Each item takes the default nature of its category.

---

## 9. Receipts

### 9.1 Products

A product is one printed receipt name and pack size at a retailer. It has an everyday name ("Instant coffee"), a brand, a store-brand flag (true when the brand is Coles), a size value and unit, a sold-by-weight flag, and a product category.

When a receipt line is imported:

| Case | Result |
|---|---|
| The name and size are known | The existing product is used |
| The name is known in another pack size, and reviewed | A new product is created with the same everyday name, brand and category. No review needed |
| The name is new | A new product is created under Other, needing review, and sent to the AI if it is on |

The AI returns an everyday name, a brand and a product category. Its answer is applied and the product stays in Review.

**Editing a product:** the everyday name, brand and product category can be changed. By default the change is applied to every product with the same printed name in other pack sizes. Editing or confirming a product clears its review flag.

### 9.2 Product categories

52 product categories in 6 groups come with the app (section 13.5). Some are marked essential.

### 9.3 Binding a receipt to its bank payment

A receipt and a bank transaction are the same purchase when all of these hold:

1. The bank transaction's merchant is the receipt's shop.
2. The amount is the receipt's amount paid, to the cent.
3. The bank posted it on the purchase day or up to 5 days later.
4. No other receipt is already linked to that transaction.

When several transactions qualify, the best is chosen in this order: the bank's value date equals the purchase day; the store number appears in the description; the fewest days between purchase and posting.

Matching runs after every import, so a receipt uploaded before its statement links when the statement arrives.

| Match status | Meaning | Counted as spending |
|---|---|---|
| `linked` | Bound to a bank transaction | Through the bank transaction only |
| `awaiting_statement` | The member's statements do not yet reach 5 days past the purchase | Yes, as provisional spending in the built-in groceries category |
| `no_bank_match` | The statements cover the date and no payment was found | No. Listed in Review |

A receipt fully paid with Flybuys (nothing paid by card or cash) is not matched and not counted.

**By hand:** a receipt can be linked to any expense transaction, or unlinked. The transaction must not be linked to another receipt and must not have an item breakdown.

---

## 10. How every figure is worked out

Every figure comes from one list of ledger entries, built by `backend/app/services/ledger.py`.

### 10.1 The entries

| Entry | From | Notes |
|---|---|---|
| Bank | One bank transaction | Its amount, category, subcategory, nature and merchant |
| Item | One item of a broken-down expense | The item's amount and category, the payment's date and merchant |
| Bank remainder | The unassigned part of a broken-down expense | The payment's own category |
| Receipt | A receipt awaiting its statement | Provisional. The built-in groceries category, subcategory the retailer, nature variable, on the purchase date, on the receipt owner's account |

Pages that take a period filter the entries by date (inclusive at both ends) and, optionally, by account.

### 10.2 Totals

| Figure | Definition |
|---|---|
| Income | Entries of kind `income`: salary, refunds, other income |
| Salary | Entries in the built-in salary category |
| Savings in | Entries of kind `savings_in` |
| Savings out | Entries of kind `savings_out` |
| Expenses | Entries of kind `expense` |
| Living costs | Expenses that are not one-time |
| One-time costs | Expenses with the nature `one_time` |
| Provisional | Expenses that come from receipts awaiting a statement |
| Money in | Income plus savings in |
| Money out | Expenses plus savings out |
| Net | Money in minus money out |
| Income minus living | Income minus living costs |

Transfers appear in none of these.

**Month by month:** the same totals for each calendar month in the period.

### 10.3 Money flow

The money-flow chart has three columns: where money came from, the household accounts, and where it went.

- Sources are the income and savings-in categories.
- Destinations are the expense and savings-out categories. The 8 largest are shown and the rest are combined as "Other spending".
- If more came in than went out, the difference is a destination called "Kept in accounts". If more went out, the difference is a source called "From existing balance". The two sides always balance.

### 10.4 Income, expenses and merchants

| View | What it holds |
|---|---|
| Income by source | One row per kind, category and merchant: count, total, month by month, first and last date. Includes savings in |
| Expenses by category | Per category: total, count, share of all expenses, one-time part, provisional part, month by month, and its subcategories and merchants with their totals |
| Merchants | Per merchant: total, visits (distinct payments), items, average per visit, the categories it appears under, month by month, first and last date |
| One merchant | The above for that merchant, its spending by category and subcategory, every entry, and for a shop with receipts: receipt count, receipt total, amount paid, spending by product group and category, and each receipt with its match status |

### 10.5 Account balances

An account's balance is the running balance on its latest loaded transaction. Each account shows its coverage and whether it is behind the latest account.

### 10.6 Weekly run-rate

The run-rate is what a normal week costs, against regular income. It uses expenses from the averages start date onward, without provisional receipts.

**Weeks covered** for an account: the days from the averages start date to the end of that account's coverage, divided by 7.

**Fixed costs** come from the bill schedule:

| Bill | Weekly amount |
|---|---|
| Every N days | Amount x 7 / N |
| Quarterly | Amount x 4 / 52 |
| Monthly with an amount | Amount x 12 / 52 |
| Monthly with no amount | What the merchant really charged since the averages start date, divided by the payer's weeks covered. Shown as "Average of real bills" with a note such as "About $180 a month, averaged from 3 bills since 1 Aug. Last was $176.20" |

Fixed-nature spending that no scheduled bill covers (a subscription, for example) is added as a fixed cost, averaged over the account's weeks, marked "Average, not on the bill schedule" with a prompt to add it under Bills. It is dropped when nothing was paid in the last 45 days of coverage, because it was probably cancelled.

**Variable costs** are every other expense that is not one-time: grouped by category, each account's spending divided by that account's weeks, then added together. Each category shows the split by person and by subcategory.

**Income** comes from the active income sources: a weekly amount as is, a fortnightly amount halved, a monthly amount x 12 / 52.

**Totals:** income, fixed, variable, living (fixed plus variable), and what is left (income minus living). Each is also given without the built-in shopping category.

### 10.7 Bills

"Today" for planning is the last day any statement covers, not the calendar date.

**Upcoming:** every due date of every active bill from the day after "today" to the end of the projection period.

| Cadence | Due dates |
|---|---|
| Every N days | Steps of N days from a known payment date |
| Monthly | The day of the month given, capped at the 28th |
| Quarterly | Every 3 months from the next due date, capped at the 28th |

An amount is marked estimated when the bill has no fixed amount, or is quarterly.

**Missed:** a bill is missed when its usual date passed inside the statement coverage and no payment to its merchant appeared near it on the payer's account. "Near" allows 4 days for every-N-days bills, 12 for monthly and 30 for quarterly. Only bills with a merchant and at least one past payment are checked. The message reads "No payment to Lebara found in October 2026".

### 10.8 Projection

For each of the next months (3 by default, 1 to 12):

| Figure | Definition |
|---|---|
| Pay | Each income source: weekly counts its paydays in the month (Mondays when no weekday is set), fortnightly counts days / 14 rounded, monthly counts once |
| Rent | The number of every-N-days payments falling in the month, times the amount |
| Bills | Monthly bills, plus quarterly bills due that month, plus unscheduled fixed costs for the days in the month |
| Variable | The weekly variable run-rate x days in the month / 7 |
| Net | Pay minus rent, bills and variable |
| Projected balance | The current total of all account balances, plus each month's net in turn |

### 10.9 Savings and one-time costs

- **Savings:** every savings-in and savings-out entry with a running net; totals received, sent back and net; and the same per person.
- **One-time costs:** total, grouped by category and then by subcategory with count and first and last date, and every entry.

---

## 11. Data model

PostgreSQL 16. Money is `numeric(12,2)`. Tables are defined in `backend/app/models.py` and changed through Alembic migrations.

### People and access

| Table | Holds | Key fields |
|---|---|---|
| `member` | A person in the household | `display_name` (unique), `full_name`, `is_active` |
| `app_user` | A sign-in | `email` (unique), `display_name`, `password_hash`, `member_id`, `is_active`, `created_at`, `last_login_at` |

### Bank

| Table | Holds | Key fields |
|---|---|---|
| `bank_account` | One account | `member_id`, `bank`, `account_type`, `holder_name`, `bsb`, `number_last4` (unique), `covered_from`, `covered_to`, `is_active` |
| `document` | One uploaded PDF and its result | `kind` (bank_statement, receipt, unknown), `file_name`, `file_sha256` (unique), `storage_key`, `size_bytes`, `status` (imported, rejected), `message`, `account_id`, `retailer_id`, `period_from`, `period_to`, `rows_total`, `rows_new`, `rows_duplicate`, `uploaded_by_id`, `created_at`, `raw_text` |
| `category` | Where a transaction goes | `key` (unique, set on built-in categories only), `name` (unique), `kind`, `default_nature`, `tone` (chart colour), `sort_order`, `is_system`, `description` |
| `merchant` | A clean merchant name | `name` (unique), `category_id` (its usual category), `created_at` |
| `rule` | A tagging rule | `priority`, `keyword` (upper case), `keyword2`, `direction`, `date_to`, `merchant_id`, `category_id`, `subcategory`, `nature`, `frequency`, `source`, `is_active`, `created_at` |
| `bank_transaction` | One statement row | `account_id`, `document_id`, `posted_on`, `value_date`, `seq` (order within the account), `description`, `amount`, `balance`, `merchant_id`, `category_id`, `flow`, `subcategory`, `nature`, `frequency`, `categorised_by`, `review_status`, `ai_confidence`, `ai_reason`, `ai_keyword`, `note`, `created_at`, `updated_at` |
| `transaction_item` | One hand-entered item inside a payment | `transaction_id`, `line_no`, `description`, `amount` (positive), `category_id`, `subcategory`, `nature`, `created_at`. Deleted with its transaction |

### Receipts

| Table | Holds | Key fields |
|---|---|---|
| `retailer` | A shop chain | `retailer_name` (unique), `legal_name`, `abn`, `website`, `merchant_id` (the same shop on bank statements) |
| `store` | One shop | `retailer_id`, `store_number` (unique per retailer), `store_name_printed`, `store_name`, `phone`, `address`, `suburb`, `state`, `postcode` |
| `product_category` | Group > category > subcategory | `key` (unique), `group_name`, `category_name`, `subcategory_name`, `is_essential`, `sort_order` |
| `product` | A printed name and size | `retailer_id`, `receipt_name`, `size_text` (unique together), `standard_name`, `brand`, `is_store_brand`, `size_value`, `size_unit`, `is_sold_by_weight`, `category_id`, `categorised_by`, `review_status`, `ai_confidence` |
| `invoice` | One receipt | `member_id`, `store_id`, `document_id`, `invoice_number` (unique per store), `register_no`, `receipt_no`, `purchased_at`, `purchase_date`, `channel`, `item_count`, `subtotal_amount`, `discount_amount`, `total_amount`, `gst_amount`, `total_savings`, `flybuys_redeemed`, `amount_paid`, `payment_method`, `source_file_name`, `bank_transaction_id` (unique), `notes`, `created_at` |
| `invoice_item` | One receipt line | `invoice_id`, `line_no`, `product_id`, `receipt_text`, `quantity`, `unit_price`, `weight_kg`, `price_per_kg`, `gross_amount`, `discount_amount`, `discount_pct`, `deal_text`, `net_amount`, `is_on_special`, `is_gst_applicable`, `gst_amount` |
| `invoice_discount` | One printed deal line | `invoice_id`, `line_no`, `description`, `discount_type` (MULTIBUY, OFFER), `deal_quantity`, `deal_price`, `amount`, `allocation` (deal_match, line_above), `item_line_nos` |

### Planning

| Table | Holds | Key fields |
|---|---|---|
| `recurring_bill` | A scheduled bill | `name` (unique), `kind` (rent, bill), `merchant_id`, `member_id` (who pays), `cadence` (every_n_days, monthly, quarterly), `amount` (empty means "average of real bills"), `every_days`, `anchor_date`, `day_of_month`, `note`, `is_active` |
| `income_source` | Regular pay | `name` (unique), `member_id`, `merchant_id`, `amount`, `cadence` (weekly, fortnightly, monthly), `weekday` (0 is Monday), `is_active` |
| `setting` | Key and value | `average_from`, `projection_months`, `receipt_member`, `location` |

---

## 12. API

FastAPI, under `/api`. Every endpoint needs a session except where marked. It documents itself at `/docs`.

Errors are JSON with a `detail` message written for a person. 400 is a failed rule, 401 is not signed in, 404 is not found, 422 is a field that failed validation.

Endpoints marked **period** take the optional query parameters `from`, `to` (both `YYYY-MM-DD`, inclusive) and `account_id`.

### Sign-in

| Method and path | Does |
|---|---|
| `POST /api/auth/login` | Sign in with `email` and `password`. No session needed |
| `POST /api/auth/logout` | Sign out. No session needed |
| `GET /api/auth/me` | The signed-in user: id, email, display name, member |
| `POST /api/auth/password` | Change own password: `current_password`, `new_password` |
| `GET /api/health` | "ok" when the database answers. No session needed |

### Money

| Method and path | Does |
|---|---|
| `GET /api/meta` | Option lists used across the app: categories with their keys, accounts with balances, merchants, coverage, natures, frequencies, AI status |
| `GET /api/overview` (period) | Totals, money flow, month by month, categories, top 10 merchants, accounts, and alerts: transactions and products to review, receipts awaiting a statement with their amount, missed bills, AI status |
| `GET /api/income` (period) | Totals, month by month, income by source, and every income and savings-in entry |
| `GET /api/expenses` (period) | Totals, month by month, expenses by category with subcategories and merchants |
| `GET /api/expenses/categories/{id}` (period) | One category: summary, share of all expenses, every entry |
| `GET /api/merchants` (period) | Every merchant with spending |
| `GET /api/merchants/{id}` (period) | One merchant: summary, categories, subcategories, receipts if it is a shop with receipts, every entry |
| `GET /api/transactions` (period) | Bank rows, newest first. Extra filters: `category_id`, `merchant_id`, `flow`, `review`, `q` (text in the description) |
| `GET /api/transactions/{id}` | One transaction with its items, the unassigned amount, the name of the statement file it came from, and its linked receipt with lines and file |
| `PATCH /api/transactions/{id}` | Change category, subcategory, nature, frequency, merchant, note; confirm; save a rule; apply to similar |
| `PUT /api/transactions/{id}/items` | Replace the item breakdown. An empty list clears it |

### Planning

| Method and path | Does |
|---|---|
| `GET /api/planning/run-rate` | Weekly income, fixed and variable costs, coverage and totals |
| `GET /api/planning/bills` | The bill schedule, upcoming, missed, projection, current balance |
| `GET /api/planning/savings` (period) | Savings, one-time costs and totals |
| `POST /api/planning/bills` | Add a bill |
| `PUT /api/planning/bills/{id}` | Change a bill |
| `DELETE /api/planning/bills/{id}` | Delete a bill |
| `GET /api/planning/income-sources` | Every income source |
| `POST /api/planning/income-sources` | Add an income source |
| `PUT /api/planning/income-sources/{id}` | Change an income source |
| `DELETE /api/planning/income-sources/{id}` | Delete an income source |

**Bill rules:** name required and unique. Every-N-days needs the number of days (1 to 366), a known payment date and an amount. Quarterly needs its next due date and an amount. Monthly needs a day of the month (1 to 31); its amount may be left empty to use the average of real bills. A merchant named on a bill is created if it does not exist.

**Income source rules:** name required and unique, amount greater than zero, cadence weekly, fortnightly or monthly, weekday 0 to 6.

### Coles spending

| Method and path | Does |
|---|---|
| `GET /api/spending/dataset` | Every receipt table in one response: members, retailers, stores, product categories, products, invoices with match status, invoice items, invoice discounts |
| `GET /api/spending/product-categories` | The product category list |
| `PATCH /api/spending/products/{id}` | Change a product's everyday name, brand or category; confirm; apply to the same name in other sizes |
| `PUT /api/spending/invoices/{id}/link` | Link a receipt to a bank transaction by hand, or unlink it |

### Data

| Method and path | Does |
|---|---|
| `POST /api/imports` | Upload PDFs (`files`, and `dry_run`). Returns a result per file, counts by status and AI status |
| `GET /api/imports` | Import history |
| `GET /api/imports/{id}/file` | The original PDF, served for viewing in the browser |
| `GET /api/review/count` | Counts for the sidebar badge: transactions, products, receipts with no bank match, and their sum |
| `GET /api/review` | The review queue: transactions, products, receipts with no bank match, receipts awaiting a statement |
| `POST /api/review/transactions/confirm` | Confirm several transactions (`ids`, `save_rules`) |
| `POST /api/review/products/confirm` | Confirm several products |
| `POST /api/review/categorise` | Send everything still uncategorised to the AI |

**Confirming transactions:** a transaction still Uncategorised is skipped, because there is nothing to confirm. With `save_rules` on (the default), each confirmed transaction that has an AI keyword and a merchant becomes a rule. The response gives the numbers confirmed, rules saved and skipped.

### Settings

| Method and path | Does |
|---|---|
| `GET /api/settings/categories` | Categories with how many transactions and rules use each |
| `POST /api/settings/categories` | Add a category |
| `PUT /api/settings/categories/{id}` | Change a category |
| `DELETE /api/settings/categories/{id}` | Delete a category |
| `GET /api/settings/rules` | Rules in the order they are tried |
| `POST /api/settings/rules` | Add a rule. It is tried first |
| `PUT /api/settings/rules/{id}` | Change a rule |
| `DELETE /api/settings/rules/{id}` | Delete a rule |
| `POST /api/settings/rules/reapply` | Re-run the rules over transactions not set by a person or the AI |
| `GET /api/settings/household` | Members, accounts with balances, users, general settings |
| `GET /api/settings/setup` | What the install holds so far, for the checklist: counts of members, accounts, imported statements, receipts, bills and income sources, whether the averages date is saved, whether AI is on |
| `PUT /api/settings/general` | Averages start date, projection months (1 to 12), who receipts belong to, where the household lives |
| `POST /api/settings/members` | Add a member |
| `POST /api/settings/accounts` | Add a bank account |
| `POST /api/settings/users` | Add a user |
| `PUT /api/settings/users/{id}` | Change a user, deactivate, or set a new password |

**Category rules:**

- A new category is income or expense. Savings and transfer categories are built in.
- An expense category has a default nature: fixed, variable or one-time.
- Colour is one of: brand, violet, amber, blue, orange, green, red, gray.
- Names are unique, ignoring case.
- A built-in category cannot be deleted and keeps its side of the ledger. Its name, colour, description and default nature can change.
- A category cannot be deleted while a transaction, item or rule uses it: "N transaction(s) or rule(s) still use this category. Move them to another category first."

**Rule fields:** keyword (3 to 160 characters), second keyword, direction, valid-to date, merchant name (created if new), category, subcategory, nature, frequency, active.

**Household rules:**

- Member names are unique, ignoring case.
- A bank account needs a member and 4 digits that no other account uses. The bank defaults to CommBank.
- A user needs a valid email that no other user has, a display name, and a password of at least 10 characters when created. A password is optional when changing a user.
- "You cannot deactivate your own sign-in."

---

## 13. Starting data

`seed` adds everything below when it is missing. It never changes a row that exists, so it is safe to run again. All of it can be changed in the app afterwards.

Every install gets sections 13.1 to 13.5. A household's own data is in none of them: it is entered in the app or loaded from a household file (section 13.6).

### 13.1 People

None, except that each sign-in in `SEED_USERS` can name a member, who is created if missing. So a new install usually starts with its first one or two people and no bank accounts.

### 13.2 Built-in categories

18 categories, each with a fixed key. All can be renamed; none can be deleted.

| Key | Name | Kind | Default nature | For |
|---|---|---|---|---|
| `salary` | Salary | income | recurring | Pay from an employer |
| `refunds` | Refunds | income | variable | Money back from a shop. Money in that no rule recognises lands here |
| `other_income` | Other income | income | variable | Any other money earned |
| `savings_in` | Savings brought in | savings_in | savings | Own savings moved in from elsewhere. Never counted as income |
| `savings_out` | Savings sent out | savings_out | savings | Savings moved back out |
| `transfer` | Internal transfer | transfer | transfer | Between the household's own accounts. Left out of totals |
| `rent` | Rent | expense | fixed | Rent or mortgage payments |
| `groceries` | Groceries | expense | variable | Supermarkets and food shops. Provisional receipt spending lands here |
| `bills` | Bills & utilities | expense | fixed | Phone, internet, electricity, water, insurance, subscriptions |
| `shopping` | Shopping | expense | variable | Department stores, online marketplaces, hardware. The run-rate also shows figures without it |
| `petrol` | Petrol | expense | variable | Fuel |
| `transport` | Transport | expense | variable | Tolls, parking, registration, public transport |
| `dining` | Dining & takeaway | expense | variable | Restaurants and takeaway |
| `health` | Health | expense | variable | Chemist and medical |
| `personal_care` | Personal care | expense | variable | Haircuts and grooming |
| `school` | School & kids | expense | variable | School fees, books, activities |
| `donations` | Donations | expense | variable | Charity |
| `uncategorised` | Uncategorised | expense | variable | Not recognised yet. Money out that no rule recognises lands here. Always listed last |

There is no built-in one-time category. A household adds its own, for example "Moving in", with the nature one-time.

### 13.3 Starter rules

39 rules for national chains, added only when the install has no rules at all.

| Category | Keywords |
|---|---|
| Groceries | Coles, Aldi, Woolworths, IGA, Bakers Delight |
| Shopping | Amazon, Temu, Kmart, Officeworks, Bunnings, Big W, Target, IKEA, eBay |
| Petrol | Ampol, Caltex, Shell, 7-Eleven, BP, United Petrol |
| Transport | Linkt (tolls) |
| Dining & takeaway | Uber Eats, Menulog, DoorDash, KFC, McDonald's, Hungry Jack's |
| Health | Chemist Warehouse, Priceline |
| Bills & utilities | Telstra, Optus, Vodafone, Lebara, Alinta, Netflix, Spotify, OpenAI |
| School & kids | Scholastic |
| Refunds | The cents PayPal sends to verify an account |

A household's own rules, from its file or saved in the app, are tried before these. A starter rule is left out when the household file already has an open-ended rule for the same keyword and direction.

### 13.4 Settings

| Setting | Starting value | Used for |
|---|---|---|
| `projection_months` | 3 | How many months to project |
| `average_from` | Not set | Where weekly averages start. Until it is saved, the first day any statement covers is used |
| `receipt_member` | Not set | Whose card pays for supermarket receipts. Until it is saved, the first member |
| `location` | Not set | Town or region, given to the AI |

No bills and no regular income come with the app.

### 13.5 Coles catalogue

- 1 retailer (Coles) and no stores. A store is added when its first receipt is imported, named from what the receipt prints.
- 452 products with an everyday name, brand and category, covering 120 brands. 129 are Coles store brand.
- 52 product categories. Those marked * are essential.

| Group | Category | Subcategories |
|---|---|---|
| Food & groceries | Fruit & vegetables | Fruit*, Vegetables*, Salad & herbs* |
| | Meat & seafood | Chicken*, Beef & lamb*, Pork & sausages*, Fish & seafood* |
| | Deli & ready meals | Deli meats*, Ready meals* |
| | Dairy, eggs & fridge | Milk*, Cheese*, Yoghurt*, Eggs* |
| | Bakery | Bread*, Wraps & rolls*, Cakes & sweet bakery |
| | Pantry | Rice, grains & pulses*, Pasta & noodles*, Sauces & condiments*, Herbs, spices & oils*, Baking*, Canned food*, Breakfast & spreads*, Soups & stock* |
| | Snacks & sweets | Chips & crackers, Biscuits, Chocolate & lollies, Nuts & party mix |
| | Frozen | Frozen meals & meat*, Frozen vegetables & chips*, Ice cream |
| | Drinks | Coffee & tea*, Juice & soft drinks, Health drinks* |
| Household | Cleaning & laundry | Laundry*, Cleaning products*, Cleaning tools* |
| | Paper & wraps | Toilet paper & tissues*, Paper towel, wraps & bags* |
| | Kitchen & home | Kitchenware & storage, Party supplies, Shopping bags, Stationery |
| Personal care | Toiletries | Hair care*, Oral care*, Body & sun care* |
| | Health | Vitamins & supplements* |
| Clothing & accessories | Clothing | Socks* |
| | Accessories | Umbrellas & rainwear |
| Kids & toys | Toys | Toys & craft kits |
| | School | School supplies* |
| Other | Other | Other |

### 13.6 The household file

Optional. One household's own starting data, as JSON, at `data/household.json` (or wherever `HOUSEHOLD_FILE` points). `household.example.json` in the project root is a complete sample. `make setup` and `make seed` load it.

| Part | Holds | Matched by |
|---|---|---|
| `members` | People: display name and full name | Display name |
| `accounts` | Bank accounts: owner, last 4 digits, bank, account type | Last 4 digits |
| `builtin_categories` | The household's own name, colour and description for a built-in category, by key | Used only when the category is first created |
| `categories` | Extra categories: name, kind, default nature, colour, description | Name |
| `rules` | Tagging rules, in the order to try them: keyword, second keyword, direction, end date, merchant, category (by key or name), subcategory, nature, frequency | Added only when the install has no rules |
| `bills` | Scheduled bills: name, type, merchant, payer, cadence, amount, days, dates, note | Name |
| `income` | Regular pay: name, who it is paid to, merchant, amount, cadence, weekday | Name |
| `settings` | `average_from`, `projection_months`, `receipt_member`, `location` | Key |
| `stores` | Coles stores with a tidy name, suburb, state and postcode | Store number |

Rules for the file:

- Every part is optional. An empty or missing file means the install starts empty.
- A row that already exists is never changed. To change something later, use the app.
- A category named in a rule must exist, as a built-in key or by name, or the seed stops with a message naming it.
- The file is read from the `data/` folder, which is kept out of git, so it stays private.

---

## 14. Running, settings, security and tests

### 14.1 Commands

Everything runs through the `Makefile`. `make` on its own lists every command.

| Command | Does |
|---|---|
| `make setup` | First time: creates `.env`, installs both halves, starts the database, creates the tables, adds the starting data and the household file if there is one |
| `make dev` | Database, API on port 8000 and web app on port 5173, reloading on change |
| `make api`, `make web`, `make db`, `make stop` | Run or stop one part |
| `make migrate`, `make migration m="..."` | Apply migrations; write a new one after changing the tables |
| `make seed` | Add any missing starting data, and anything new in the household file |
| `make import`, `make import-check` | Import every PDF in `data/`; or show what would happen, saving nothing |
| `make categorise` | Send uncategorised rows and products to the AI |
| `make backup` | Save the database to a dated, compressed file |
| `make test`, `make build`, `make check` | Backend tests; web build; both |

The backend command line (`python -m app.cli`) has: `migrate`, `seed`, `import-folder`, `import FILE...`, `set-password EMAIL` and `categorise`.

### 14.2 Settings

All settings are environment variables, read from `.env` in the project root.

| Variable | Default | For |
|---|---|---|
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_PORT` | `metrogoose`, none, `metrogoose`, `5432` | The database container |
| `DATABASE_URL` | Local PostgreSQL | Where the API connects |
| `SECRET_KEY` | none | Signs sessions |
| `SESSION_HOURS` | `168` | How long a sign-in lasts |
| `COOKIE_SECURE` | `false` | `true` when served over HTTPS |
| `CORS_ORIGINS` | `http://localhost:5173` | Browser origins allowed to call the API |
| `ANTHROPIC_API_KEY` | empty | Turns AI categorisation on |
| `ANTHROPIC_MODEL` | `claude-opus-5-5` | The model |
| `STORAGE_BACKEND` | `local` | Where PDFs are kept. Only `local` is built |
| `DATA_DIR` | `./data` | The folder for PDFs |
| `HOUSEHOLD_FILE` | `<DATA_DIR>/household.json` | An optional household file (section 13.6) |
| `TIMEZONE` | `Australia/Sydney` | The time zone receipts are printed in |
| `SEED_USERS`, `SEED_PASSWORD` | example values | First users: `email:Display name:Member name`, comma separated. The member is created if it does not exist |

### 14.3 How it runs

| Piece | Local | In containers |
|---|---|---|
| Database | PostgreSQL 16 in Docker, on `127.0.0.1:5432`, data in a named volume | The same |
| API | uvicorn on port 8000, reloading | `backend/Dockerfile`: applies migrations, adds missing starting data, then serves. Port 8000 |
| Web app | Vite on port 5173, sending `/api` to the API | `frontend/Dockerfile`: built, then served by nginx on port 8080. nginx sends `/api` to the API and serves the app for every other path. Uploads up to 50 MB |

`docker compose --profile app up -d --build` runs all three in containers. Every published port is bound to `127.0.0.1`.

### 14.4 Security and privacy

- Passwords are argon2 hashes. Sessions are signed, http-only cookies.
- Every data endpoint needs a session.
- The sign-in form does not reveal whether an email has an account.
- Stored files are read only from inside the data folder.
- `.env`, the `data/` folders, PDFs and database dumps are kept out of git.
- The AI is sent descriptions and product names only (section 8.6).
- Tests run on a separate database with made-up data.

### 14.5 Tests

33 backend tests, run with `make test`, on the `metrogoose_test` database, with a made-up household. They never call the AI.

| File | Checks |
|---|---|
| `test_0_seed` | A new install with no household file gets the built-in categories and starter rules and nothing else; seeding twice adds nothing; every page loads on an empty household |
| `test_1_parsers` | Document recognition; both statement layouts; a misread amount breaks the balance check; a receipt adds up and shares its deal; a receipt that does not add up is reported; a non-receipt is refused |
| `test_2_ledger` | Import counts; a household's own rules and the starter rules tag together; a receipt links to its bank row; an unknown product waits for review; savings and transfers stay out of income; the money flow balances; an unlinked receipt after coverage is provisional |
| `test_3_api` | Everything needs a login; overview; an item breakdown moves money between categories only; a receipt-linked payment cannot be broken down; recategorise and save a rule; review and confirm a product; planning endpoints; a custom category's life; a built-in category can be renamed and the figures still find it; the setup status; a non-PDF upload is rejected |
| `test_4_ai` | Off without a key; a suggestion is applied and flagged; a wrong-direction category and an invented keyword are ignored; product suggestions; an API failure never breaks an import; large batches are split |

The web app is checked by `make build`, which must finish with no errors. It has no automated tests.

---

## 15. Not built

| Area | Not built |
|---|---|
| Documents | Any bank other than CommBank. Any retailer other than Coles. Coles online orders. Scanned or photographed documents |
| Import | Deleting or undoing an import. Deleting a transaction or a receipt. Entering a transaction by hand |
| Household | Changing or removing a member. Changing or removing a bank account. Deleting a user (a user can be deactivated). A step-by-step setup wizard: a new household uses the checklist and the ordinary pages |
| Access | Roles or per-person permissions. Password reset by email. A second sign-in factor. A limit on sign-in attempts |
| Merchants | A page to rename, merge or delete merchants. Merchants are created through rules, bills and transaction edits |
| Product categories | Adding or changing product categories in the app |
| Hosting | AWS. Storing PDFs in S3 (`STORAGE_BACKEND=s3` raises an error). A build and deploy pipeline. See [aws-deployment.md](aws-deployment.md) |
| Quality | Automated tests for the web app. A linter |
| Rules | Changing the order rules are tried in. New rules always go first |
| Categories | Moving every transaction from one category to another in one step. Merging categories |
| Review | Skipping or dismissing an item. Marking a receipt as paid in cash |
| Appearance | A control for text size, font or brand colour. The code can apply all three, but no page sets them |
| Other | Budgets or spending targets. Notifications or email. Other currencies. Keyboard shortcuts. A search across the whole app |

### 15.1 Known gaps in what is built

Found while reading the code for this document. None stops the app working.

| Where | Gap |
|---|---|
| Transaction panel | The merchant cannot be cleared: an emptied Merchant field is ignored on save |
| Transaction panel | A rule text of 1 or 2 characters shows "This text is not in the description above" when the real problem is its length |
| Panels and dialogs | The Escape key does not close the transaction panel or the form dialogs. They close with the X, Cancel, or a click outside |
| Closing the transaction panel | A payment opened from Income, a category, a merchant or Savings closes back to Transactions, not to the page it was opened from |
| Saved views | "Save view" is offered on the payments table, the Expenses tables and the one-time costs table, but those tables show no view chips, so a view saved there cannot be picked again |
| Saved views | The payments table uses one saved-view list for every category and one for every merchant |
| Expenses, by category | Shows 50 rows with no paging. A household with more than 50 categories would not see the rest |
| Expenses, by merchant | If the merchant list fails to load, the tab says "No merchants found" with no error |
| Expense category | The Labels list looks selectable but does nothing |
| Coles spending, no receipts yet | The pages say "No spending matches these filters" when nothing has been imported at all |
| Coles spending overview | With a group filter on, "Paid with Flybuys", "Latest invoices" and the awaiting alert still count whole receipts |
| Products | The price history shows the shelf price, so specials and deals do not appear in the line |
| Import | The upload box sits inside the history frame, so if the history fails to load the whole page is replaced by "This page did not load" |
| Review | "Confirm all" on Products also confirms products still marked "Not set" |
| Sign-in | "Your session ended" also shows on a first visit to a deep link |
| Page titles | The browser tab reads "Expense category" and "Merchant", not the actual name |
| Income form | Fortnightly and monthly pay have no payday, so the projection estimates their count |
| Upcoming bills | The "Rent" view matches bills paid every N days, not bills of type Rent |
| Browser state | Saved views, the period and estimator edits are not cleared at sign-out, so the next person on the same browser sees them |
| Code | `useForm` and `useFillHeight` are not used by any page |

---

## 16. What limits who can use it

Nothing in the code or the pages is about one household: no names, employers, places, amounts or dates. Built-in categories are found by key, so each household names them as it likes, and page text follows those names.

What still limits it:

| Limit | Detail |
|---|---|
| Documents | Only CommBank transaction listings and Coles in-store receipts are read. A household with another bank can run the app but has nothing to import |
| Country | Australian dollars, Australian date formats, and starter rules for Australian chains. The AI is told the household is Australian and banks with CommBank |
| One household per install | No sign-up, and every user sees everything. A second household needs its own install and database |
| Setting up | A new household adds its people, accounts, bills and income by hand, or writes a household file. Members and bank accounts cannot be changed or removed once added (section 15) |
