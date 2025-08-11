import ast
from dynamic_rag.jachurao.backend.rag import retrieve_weights
import os
def credit_history_score(credit_score):
    if credit_score < 350:
        return 0, 0.0
    score_normalized = (credit_score - 350) / (850 - 350)
    value = round(score_normalized * 30)
    weighted = round(score_normalized, 2)
    return value, weighted


def risk_rating_score(risk_rating):
    return {
        1: 1.0, 2: 0.8, 3: 0.6, 4: 0.4
    }.get(risk_rating, 0.2)


def age_factor_score(age):
    if age < 18:
        return 0.0
    elif age > 60:
        return 0.2
    score_normalized = 1 - ((age - 18) / (60 - 18))
    return round(score_normalized, 2)


def association_score(years_with_bank):
    if years_with_bank <= 0:
        return 0.0
    elif years_with_bank > 10:
        return 0.4
    score_normalized = 1 - ((years_with_bank - 1) / 9) * 0.6
    return round(score_normalized, 2)


def past_transaction_score(past_txn_value):
    if 1 <= past_txn_value <= 3:
        return 0.2
    elif 4 <= past_txn_value <= 6:
        return 0.6
    elif 7 <= past_txn_value <= 8:
        return 0.8
    else:
        return 1.0


def calculate_fd_discount(credit_score, risk_rating, age, years_with_bank, past_txn_value, market_trend_value, weights):
    if credit_score < 350:
        return 0, 0.0

    _, credit = credit_history_score(credit_score)
    risk = risk_rating_score(risk_rating)
    age_factor = age_factor_score(age)
    association = association_score(years_with_bank)
    past_txn = past_transaction_score(past_txn_value)
    market_value = round(market_trend_value / 10, 2)

    weighted_score = round(
        weights[0] * credit +
        weights[2] * risk +
        weights[1] * age_factor +
        weights[3] * association +
        weights[5] * past_txn +
        weights[4] * market_value,
        2
    )

    discount_bps = int(10 + (weighted_score * 90))
    return discount_bps, weighted_score


def calculate_home_loan_interest_rate(base_rate, fd_discount_bps):
    rebate = (fd_discount_bps / 100) * 1.5  # max 1.5% reduction
    final_rate = base_rate - rebate
    return round(final_rate, 2)


def calculate_home_loan_emi(principal, annual_rate, tenure_years):
    monthly_rate = (annual_rate / 100) / 12
    tenure_months = tenure_years * 12
    emi = (principal * monthly_rate * (1 + monthly_rate) ** tenure_months) / ((1 + monthly_rate) ** tenure_months - 1)
    total_payment = emi * tenure_months
    total_interest = total_payment - principal
    return round(emi, 2), round(total_interest, 2), round(total_payment, 2)


def process_loan_application(input_data,loan_data):
    """
    Process a home loan application with the given input data.

    Args:
        input_data (dict): Dictionary containing loan application details:
            - credit_score: Applicant's credit score
            - risk_rating: Risk rating (lower is better)
            - age: Applicant's age
            - cuss_score: Customer score (used to derive years_with_bank)
            - past_trans: Past transaction value
            - trend_score: Market trend score
            - tenure: Loan tenure in years
            - loan_amount: Loan amount in rupees

    Returns:
        dict: Loan calculation results including FD discount, interest rate, EMI details
    """
    # Bank name is hardcoded as per requirement
    bank = "HDFC"

    # Extract values from input_data with defaults
    credit_score = input_data.get('credit_score', 0)
    risk_rating = input_data.get('risk_rating', 5)  # Default to medium risk
    age = input_data.get('age', 30)

    # Derive years_with_bank from cuss_score (customer score)
    years_with_bank = input_data.get('cuss_score', 0)

    # Use past_trans directly as past_txn_value
    past_txn_value = input_data.get('past_trans', 0)

    # Market trend value from trend_score
    market_trend_value = input_data.get('trend_score', 5)

    # Loan details
    loan_amount = loan_data.get('loan_amount', 0)
    tenure_years = loan_data.get('tenure', 20)

    # Standard base home loan rate
    base_home_loan_rate = 9.0

    # Get weights for calculations
    weights = ast.literal_eval(
        retrieve_weights("faiss_index", r"R:/download/Aku/Aku/dynamic_rag/jachurao/backend/interest_calculation_explainers.txt", "faiss_index", bank))

    # Calculate FD discount
    fd_discount_bps, fd_score = calculate_fd_discount(
        credit_score, risk_rating, age, years_with_bank, past_txn_value, market_trend_value, weights
    )

    # If credit score is too low, return early
    if fd_discount_bps == 0 and credit_score < 350:
        return {
            "status": "rejected",
            "reason": "Loan cannot be processed due to very low credit score."
        }

    # Calculate final interest rate and EMI details
    final_home_loan_rate = calculate_home_loan_interest_rate(base_home_loan_rate, fd_discount_bps)
    emi, total_interest, total_payment = calculate_home_loan_emi(loan_amount, final_home_loan_rate, tenure_years)

    # Prepare result
    result = {
        "interest_rate": final_home_loan_rate
    }

    return result


# Example usage:
def calculate_hl_interest_rate(sample_input, loan_input):
    # Sample input
    # sample_input = {
    #     "credit_score": 650,
    #     "age": 29,
    #     "past_trans": 17,
    #     "trend_score": 5.56,
    #     "cuss_score": 5.27,
    #     "risk_rating": 1
    # }
    # loan_input = {"tenure": 5,
    #     "loan_amount": 500000}
    print("Sample Input: ", sample_input)
    print("Loan Input: ", loan_input)
    result = process_loan_application(sample_input,loan_input)
    print(result)

    LOAN_FILE = r"R:/download/Aku/Aku/dynamic_rag/loan_summary.txt"

    if os.path.exists(LOAN_FILE):
        os.remove(LOAN_FILE)
    
    with open(LOAN_FILE, "w") as file:
        file.write("--- Input Details ---\n")

        file.write("\nUser Profile:\n")
        for key, val in sample_input.items():
            file.write(f"  {key.replace('_', ' ').title()}: {val}\n")

        file.write("\nLoan Info:\n")
        for key, val in loan_input.items():
            file.write(f"  {key.title()}: {val}\n")

        file.write("\n--- Evaluation Result ---\n")
        
        file.write(f"Loan Interest Rate: {result['interest_rate']}%\n\n")
    return result['interest_rate']
