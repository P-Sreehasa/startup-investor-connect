
# Common Lists for Dropdowns

INDIAN_CITIES = [
    "Mumbai", "Delhi", "Bangalore", "Hyderabad", "Chennai", "Pune", "Kolkata", "Ahmedabad", 
    "Gurgaon", "Noida", "Chandigarh", "Jaipur", "Lucknow", "Indore", "Bhopal", "Kochi", 
    "Coimbatore", "Visakhapatnam", "Nagpur", "Surat", "Vadodara", "Patna", "Ludhiana", 
    "Agra", "Nashik", "Rajkot", "Meerut", "Varanasi", "Srinagar", "Aurangabad", "Dhanbad",
    "Amritsar", "Navi Mumbai", "Allahabad", "Ranchi", "Howrah", "Jabalpur", "Gwalior", 
    "Vijayawada", "Jodhpur", "Madurai", "Raipur", "Kota", "Guwahati", "Chandigarh", 
    "Solapur", "Hubli-Dharwad", "Mysore", "Tiruchirappalli", "Bareilly", "Aligarh", 
    "Tiruppur", "Moradabad", "Jalandhar", "Bhubaneswar", "Salem", "Warangal", "Thiruvananthapuram"
]

FUNDING_STAGES = [
    "Pre-Seed (Idea Stage)",
    "Seed (Prototype/MVP)",
    "Pre-Series A (Early Traction)",
    "Series A (Growth)",
    "Series B (Expansion)",
    "Series C+ (Maturity)"
]

SECTORS = [
    "Fintech", 
    "Healthtech", 
    "Edtech", 
    "E-commerce", 
    "E-commerce (Fashion)",
    "E-commerce (Food & Beverage)",
    "SaaS", 
    "SaaS (HRTech)",
    "SaaS (LegalTech)",
    "SaaS (PropTech)",
    "AI", 
    "AI (Robotics)", 
    "Agritech", 
    "Logistics", 
    "CleanTech"
]

# Ranges for Revenue and Funding (Value in INR)
# Format: (Display Text, Approximate Max Value for Sorting/DB)
REVENUE_RANGES = [
    ("Pre-revenue (0)", 0),
    ("Less than 10 Lakhs", 1000000),
    ("10 Lakhs - 50 Lakhs", 5000000),
    ("50 Lakhs - 1 Crore", 10000000),
    ("1 Crore - 5 Crores", 50000000),
    ("5 Crores - 20 Crores", 200000000),
    ("20 Crores - 100 Crores", 1000000000),
    ("100 Crores+", 5000000000)
]

INVESTMENT_RANGES = [
    ("Less than 5 Lakhs", 0, 500000),
    ("5 Lakhs - 20 Lakhs", 500000, 2000000),
    ("20 Lakhs - 50 Lakhs", 2000000, 5000000),
    ("50 Lakhs - 1 Crore", 5000000, 10000000),
    ("1 Crore - 5 Crores", 10000000, 50000000),
    ("5 Crores - 20 Crores", 50000000, 200000000),
    ("20 Crores+", 200000000, 10000000000)
]

INVESTMENT_VALUES = [
    (0, "0"),
    (200000, "2 Lakhs"),
    (500000, "5 Lakhs"),
    (1000000, "10 Lakhs"),
    (2500000, "25 Lakhs"),
    (5000000, "50 Lakhs"),
    (10000000, "1 Crore"),
    (25000000, "2.5 Crores"),
    (50000000, "5 Crores"),
    (100000000, "10 Crores"),
    (500000000, "50 Crores"),
    (1000000000, "100 Crores+")
]


