class BPSTree:
    def __init__(self):
        # Decision tree structure with weightages
        self.criteria_weights = {
            "credit_score": {
                "low": (300, 600, 0.2),    # 20% weight
                "normal": (600, 700, 0.3), # 30% weight
                "high": (701, float("inf"), 0.5)  # 50% weight
            },
            "risk_rating": {
                "low": (0, 10, 0.4),   # 40% weight
                "moderate": (10, 30, 0.3),  # 30% weight
                "high": (30, float("inf"), 0.2)  # 20% weight
            },
            "customer_association": {
                "same_bank": 0.4,   # 40% weight
                "different_bank": 0.3,   # 30% weight
                "new_customer": 0.0    # 0% weight
            },
            "past_trans": {
                "positive": 0.4,    # 40% weight
                "negative": 0.2     # 20% weight
            },
            "age_factor": {
                "ineligible_young": (0, 21, 0.0),
                "high_priority": (21, 40, 0.4),
                "normal_priority": (41, 60, 0.3),
                "ineligible_old": (60, float("inf"), 0.0)
            },
            "market_trends": {
                "favorable": 0.3,   # 30% weight
                "neutral": 0.2,     # 20% weight
                "unfavorable": 0.1  # 10% weight
            }
        }

    def get_weight(self, value, category):
        """Finds the weightage based on value for a given category"""
        for key, (min_val, max_val, weight) in self.criteria_weights[category].items():
            if min_val <= value < max_val:
                return weight
        return 0.0  # Default if not found

    def calculate_bps(self,user_details, tenure, loan_amount):
        """Calculate the Borrower Priority Score (BPS)"""
        # Fetch weights from the tree
        credit_score = user_details["credit_score"]
        risk_rating = user_details["risk_rating"]
        age=user_details["age"]
        customer_association=user_details["cus_ass"]
        market_trends=user_details["market_trends"]
        past_trans=user_details["past_trans"]
        

        credit_weight = self.get_weight(credit_score, "credit_score")
        risk_weight = self.get_weight(risk_rating, "risk_rating")
        age_weight = self.get_weight(age, "age_factor")

        customer_weight = self.criteria_weights["customer_association"].get(customer_association, 0.0)
        past_trans_weight = self.criteria_weights["past_trans"].get(past_trans, 0.0)
        market_weight = self.criteria_weights["market_trends"].get(market_trends, 0.0)

        # Adjust for loan tenure and amount (custom logic)
        tenure_weight = min(0.2, tenure / 100)  # More tenure gives max 20% weight
        loan_weight = min(0.2, loan_amount / 500000)  # Higher loan decreases weight, capped at 20%

        # Total BPS Score (out of 1)
        total_bps = credit_weight + risk_weight + customer_weight + past_trans_weight + age_weight + market_weight + tenure_weight - loan_weight
        total_bps = max(0, min(1, total_bps))  # Keep within 0-1 range

        # Convert to 100 scale
        return total_bps * 100

 
# Example Usage
# bps_tree = BPSTree()
# bps_score = bps_tree.calculate_bps(
#     credit_score=720, 
#     risk_rating=15, 
#     customer_association="same_bank", 
#     past_trans="positive", 
#     age=35, 
#     market_trends="neutral", 
#     tenure=60, 
#     loan_amount=200000
# )

# print(f"BPS Score: {bps_score}")
