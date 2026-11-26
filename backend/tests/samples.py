"""Made-up documents in the real layouts. No personal data."""

# NetBank layout: oldest first, '-$25.00', card rows carry a value date
STATEMENT_ALEX = """
                                                                      Account Number     062000 10001111
                                                                      Page               1 of 1

Dear TEST PERSON,
Here’s your account information and a list of transactions from 01/09/26-30/09/26.
Account name                               TEST PERSON
BSB                                        062000
Account number                             10001111
Account type                               Smart Access

 Date                     Transaction details                                        Amount                  Balance
 01 Sep 2026              Fast Transfer From MORGAN LEE                            $5,000.00                 $5,000.00
                          Personal Loan Returned
 02 Sep 2026              Salary Acme Pty Ltd Acme Wages                           $1,500.00                 $6,500.00
 03 Sep 2026              Transfer to CBA Account NetBank 555000 Alex               -$900.00                 $5,600.00
 05 Sep 2026              AMAZON AU MARKETPLACE SYDNEY AUS                          -$481.86                 $5,118.14
                          Card xx0000
                          Value Date: 03/09/2026
 09 Sep 2026              Salary Acme Pty Ltd Acme Wages                           $1,500.00                 $6,618.14
 10 Sep 2026              LEBARA RECHARGE                                            -$30.00                 $6,588.14
 12 Sep 2026              Transfer to S Taylor PayID Phone from CommBank app      -$1,000.00                 $5,588.14
                          Home Expense
 15 Sep 2026              ZZTOP MYSTERY TRADER TESTVILLE AUS                          -$64.20                 $5,523.94
 20 Sep 2026              Transfer To Morgan Lee                                    -$500.00                 $5,023.94
"""

# App export layout: newest first, '$-25.00'
STATEMENT_SAM = """
                                                                   Account Number        062-000 1000 2222
Dear TEST PARTNER,
Here’s your account information and a list of transactions from 01/09/26-30/09/26.
Account name                               TEST PARTNER
BSB                                        062-000
Account number                             1000 2222
Account type                               Smart Access

 Date                     Transaction details                                        Amount                  Balance
 18 Sep 2026 KFC Testville                                                          $-27.90               $948.60
 16 Sep 2026 COLES 1234 TESTVILLE                                                   $-23.50               $976.50
 12 Sep 2026 Transfer from Alex Taylor Home Expense                               $1000.00               $1000.00
"""

RECEIPT = """
  Coles Supermarkets Australia Pty Ltd
    Tax Invoice ABN: 45 004 189 708

Store: 1234 - CS TESTVILLE SC
Phone:     02 5550 0100
Register: 002              Receipt: 9306
Date:      14/09/2026      Time:   12:16

Description                                   $

  STRAWBERRIES 250GRAM                       9.00
     2 @ $4.50 EACH
STRAWBERRIES 250G 2 FOR $7                -$2.00
% COLES FAST FLY SPRAY 300GRAM               7.60
     2 @ $3.80 EACH
  LEBANESE CUCUMBERS PERKG                   5.76
     1.476 kg NET @ $3.90/kg
  DRAGONFRUIT GELATO 500ML                   3.14

Total for 6 items:                        $23.50

EFT                                       $23.50
GST INCLUDED IN TOTAL                      $0.69

             Coles               NSW AU
14/09/26 12:16       00000000    XX0000
                     10000001234002900000
"""
