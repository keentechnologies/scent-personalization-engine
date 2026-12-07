# Normalize to 10.00 ml

Given positive relative weights:

1. sum the weights;
2. convert each to its share of 10.00 ml;
3. round each to 0.01 ml;
4. compute the rounded total;
5. correct any rounding difference;
6. final total must equal exactly 10.00.

Correction should go to the accord that can absorb the smallest proportional change without violating its role.

Never output more than two decimal places for ml.

Never output zero or negative ml for a selected accord.
