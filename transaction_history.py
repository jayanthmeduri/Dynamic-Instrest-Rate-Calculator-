import numpy as np
from scipy.special import expit  # Sigmoid function

def advanced_customer_rating(
    overdrafts, avg_balance, transactions, deposits, missed_emis, late_charges,
    stats = {
        'avg_balance_mean': 30000, 'avg_balance_std': 15000,
        'transactions_mean': 30, 'transactions_std': 10,
        'deposits_mean': 25000, 'deposits_std': 8000
    }
):
    # Z-score normalization for continuous variables
    z_balance = (avg_balance - stats['avg_balance_mean']) / stats['avg_balance_std']
    z_txn = (transactions - stats['transactions_mean']) / stats['transactions_std']
    z_deposit = (deposits - stats['deposits_mean']) / stats['deposits_std']

    # Apply sigmoid to squash influence of outliers (0–1)
    norm_balance = expit(z_balance)
    norm_txn = expit(z_txn)
    norm_deposit = expit(z_deposit)

    # Convert overdrafts, EMIs, charges to negative scores
    overdraft_penalty = np.exp(-overdrafts)         # More overdrafts = lower score
    emi_penalty = np.exp(-missed_emis)
    charge_penalty = np.exp(-late_charges)

    # Define weights for each factor (should total 1.0)
    weights = {
        'balance': 0.25,
        'txn': 0.15,
        'deposit': 0.2,
        'overdraft': 0.15,
        'emi': 0.15,
        'charges': 0.1
    }

    # Final weighted sum
    raw_score = (
        norm_balance * weights['balance'] +
        norm_txn * weights['txn'] +
        norm_deposit * weights['deposit'] +
        overdraft_penalty * weights['overdraft'] +
        emi_penalty * weights['emi'] +
        charge_penalty * weights['charges']
    )

    # Scale to 1–10
    final_rating = round(raw_score * 10, 2)
    return max(1, min(final_rating, 10))

