from dynamic_rag.jachurao.backend.rag import retrieve_weights
import ast
import os

def credit_history_score(credit_score):
    if credit_score < 350:
        return 0, 0.0  # No FD
    else:
        score_normalized = (credit_score - 350) / (850 - 350)  # Normalize between 0–1
        value = round(score_normalized * 30)
        weighted = round(score_normalized, 2)
        return value, weighted


# Risk rating score (categorical)
def risk_rating_score(risk_rating):
    return {
        1: 1.0, 2: 0.8, 3: 0.6, 4: 0.4
    }.get(risk_rating, 0.2)


# Normalized age factor score
def age_factor_score(age):
    if age < 18:
        return 0.0
    elif age > 60:
        return 0.2
    else:
        score_normalized = 1 - ((age - 18) / (60 - 18))  # Inverse scale
        return round(score_normalized, 2)


# Normalized association score
def association_score(years_with_bank):
    if years_with_bank <= 0:
        return 0.0
    elif years_with_bank > 10:
        return 0.4
    else:
        score_normalized = 1 - ((years_with_bank - 1) / 9) * 0.6  # Custom scale
        return round(score_normalized, 2)


# Past transaction score (categorical)
def past_transaction_score(past_txn_value):
    if 1 <= past_txn_value <= 3:
        return 0.2
    elif 4 <= past_txn_value <= 6:
        return 0.6
    elif 7 <= past_txn_value <= 8:
        return 0.8
    else:
        return 1.0


# FD discount calculator with detailed breakdown
def calculate_fd_discount(credit_score, risk_rating, age, years_with_bank, past_txn_value, market_trend_value, weights,
                          verbose=False):
    if credit_score < 350:
        return 0, 0  # No FD

    _, credit = credit_history_score(credit_score)
    risk = risk_rating_score(risk_rating)
    age_factor = age_factor_score(age)
    association = association_score(years_with_bank)
    past_txn = past_transaction_score(past_txn_value)
    market_value = round(market_trend_value / 10, 2)

    # Weighted contributions
    credit_weight = weights[0] * credit
    risk_weight = weights[2] * risk
    age_weight = weights[1] * age_factor
    association_weight = weights[3] * association
    past_txn_weight = weights[5] * past_txn
    market_weight = weights[4] * market_value

    weighted_score = round(
        credit_weight + risk_weight + age_weight +
        association_weight + past_txn_weight + market_weight,
        2
    )

    discount_bps = int(10 + (weighted_score * 90))  # 10–100 bps

    if verbose:
        print("\n--- Factor Contribution Breakdown ---")
        total_score = (
                credit_weight + risk_weight + age_weight +
                association_weight + past_txn_weight + market_weight
        )

        def pct(val): return (val / total_score) * 100

        print(f"Credit Score Contribution:        {credit_weight:.2f} ({pct(credit_weight):.1f}%)")
        print(f"Risk Rating Contribution:         {risk_weight:.2f} ({pct(risk_weight):.1f}%)")
        print(f"Age Factor Contribution:          {age_weight:.2f} ({pct(age_weight):.1f}%)")
        print(f"Association (Years) Contribution: {association_weight:.2f} ({pct(association_weight):.1f}%)")
        print(f"Past Transaction Contribution:    {past_txn_weight:.2f} ({pct(past_txn_weight):.1f}%)")
        print(f"Market Trend Contribution:        {market_weight:.2f} ({pct(market_weight):.1f}%)")
        print(f"Total Weighted Score:             {weighted_score:.2f}")
        print(f"FD Discount (bps):                {discount_bps}")

    return discount_bps, weighted_score


# Compound interest calculation
def calculate_maturity_amount(principal, annual_rate, tenure_months, compounding_frequency=4):
    time_years = tenure_months / 12
    rate_decimal = annual_rate / 100
    maturity_amount = principal * (1 + rate_decimal / compounding_frequency) ** (compounding_frequency * time_years)
    interest_earned = maturity_amount - principal
    return round(interest_earned, 2), round(maturity_amount, 2)


def process_fd_application(input_data,loan_data):
    """
    Process a fixed deposit application with the given input data.

    Args:
        input_data (dict): Dictionary containing application details:
            - credit_score: Applicant's credit score
            - risk_rating: Risk rating (lower is better)
            - age: Applicant's age
            - cuss_score: Customer score (used as years_with_bank)
            - past_trans: Past transaction value
            - trend_score: Market trend score
            - principal: FD principal amount
            - tenure: FD tenure in months

    Returns:
        dict: FD calculation results including discount, interest rate, maturity amount
    """
    # Bank name is hardcoded
    bank = "SBI"

    # Extract values from input_data with defaults
    credit_score = input_data.get('credit_score', 0)
    risk_rating = input_data.get('risk_rating', 5)
    age = input_data.get('age', 30)

    # Use cuss_score as years_with_bank
    years_with_bank = input_data.get('cuss_score', 0)

    # Use past_trans as past_txn_value
    past_txn_value = input_data.get('past_trans', 0)

    # Market trend value from trend_score
    market_trend_value = input_data.get('trend_score', 5)

    # FD details
    principal = loan_data.get('principal', 100000)
    tenure_months = loan_data.get('tenure', 12)

    # Base FD interest rate
    base_interest_rate = 7.5

    # Get weights for calculations
    weights = ast.literal_eval(
        retrieve_weights("faiss_index", r"R:/download/Aku/Aku/dynamic_rag/jachurao/backend/interest_calculation_explainers.txt", "faiss_index", bank))

    # Calculate FD discount
    discount_bps, weighted_score = calculate_fd_discount(
        credit_score,
        risk_rating,
        age,
        years_with_bank,
        past_txn_value,
        market_trend_value,
        weights
    )

    # If credit score is too low, return early
    if discount_bps == 0 and credit_score < 350:
        return {
            "status": "rejected",
            "reason": "FD cannot be provided due to low credit score."
        }

    # Calculate final FD interest rate
    final_rate = base_interest_rate + (discount_bps / 100)

    # Calculate maturity amount
    interest_earned, maturity_amount = calculate_maturity_amount(
        principal, final_rate, tenure_months
    )

    # Get factor contributions for detailed breakdown
    _, credit = credit_history_score(credit_score)
    risk = risk_rating_score(risk_rating)
    age_factor = age_factor_score(age)
    association = association_score(years_with_bank)
    past_txn = past_transaction_score(past_txn_value)
    market_value = round(market_trend_value / 10, 2)

    # Calculate weighted contributions
    credit_weight = weights[0] * credit
    risk_weight = weights[2] * risk
    age_weight = weights[1] * age_factor
    association_weight = weights[3] * association
    past_txn_weight = weights[5] * past_txn
    market_weight = weights[4] * market_value

    total_score = (
            credit_weight + risk_weight + age_weight +
            association_weight + past_txn_weight + market_weight
    )

    # Prepare detailed breakdown
    factor_breakdown = {
        "credit_score": {
            "value": round(credit_weight, 2),
            "percentage": round((credit_weight / total_score) * 100, 1)
        },
        "risk_rating": {
            "value": round(risk_weight, 2),
            "percentage": round((risk_weight / total_score) * 100, 1)
        },
        "age_factor": {
            "value": round(age_weight, 2),
            "percentage": round((age_weight / total_score) * 100, 1)
        },
        "association": {
            "value": round(association_weight, 2),
            "percentage": round((association_weight / total_score) * 100, 1)
        },
        "past_transaction": {
            "value": round(past_txn_weight, 2),
            "percentage": round((past_txn_weight / total_score) * 100, 1)
        },
        "market_trend": {
            "value": round(market_weight, 2),
            "percentage": round((market_weight / total_score) * 100, 1)
        }
    }

    # Prepare result
    result = {
        "status": "approved",
        "interest_rate": round(final_rate, 2),
        "factor_breakdown": factor_breakdown
    }

    return result


# Example usage:
def fd_main(sample_input,loan_input):
    # Sample input
    # sample_input = {
    #     "credit_score": 650,
    #     "age": 29,
    #     "past_trans": 8,
    #     "trend_score": 7,
    #     "cuss_score": 3,
    #     "risk_rating": 2
    # }
    # loan_input = {"tenure": 24,
    #     "principal": 100000}

    result = process_fd_application(sample_input,loan_input)

    if result["status"] == "rejected":
        print(result["reason"])
    else:
        print("\n--- Fixed Deposit Summary ---")
        print(f"FD Interest Rate: {result['interest_rate']}%")


        print("\n--- Factor Contribution Breakdown ---")
        for factor, details in result["factor_breakdown"].items():
            print(f"{factor.replace('_', ' ').title()} Contribution: {details['value']} ({details['percentage']}%)")
    
    FD_FILE = r"R:/download/Aku/Aku/dynamic_rag/fd_summary.txt"

    if os.path.exists(FD_FILE):
        os.remove(FD_FILE)

    with open(FD_FILE, "w") as file:
        file.write("--- Input Details ---\n")
        
        file.write("\nUser Profile:\n")
        for key, val in sample_input.items():
            file.write(f"  {key.replace('_', ' ').title()}: {val}\n")
        
        file.write("\nLoan Info:\n")
        for key, val in loan_input.items():
            file.write(f"  {key.title()}: {val}\n")

        file.write("\n--- Evaluation Result ---\n")
        if result["status"] == "rejected":
            file.write("Application Status: Rejected\n")
            file.write("Reason: " + result["reason"] + "\n")
        else:
            file.write("Application Status: Approved\n")
            file.write(f"FD Interest Rate: {result['interest_rate']}%\n\n")

            file.write("--- Factor Contribution Breakdown ---\n")
            for factor, details in result["factor_breakdown"].items():
                factor_name = factor.replace('_', ' ').title()
                value = details['value']
                percentage = details['percentage']
                file.write(f"{factor_name} Contribution: {value} ({percentage}%)\n")
    return result['interest_rate']